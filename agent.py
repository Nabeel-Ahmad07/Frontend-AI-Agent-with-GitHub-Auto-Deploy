import requests
import os
import re
import time
import subprocess
import shutil
import json


API_KEY = "INSERT YOUR API KEY HERE"

# -------------------- GITHUB SETUP --------------------

def run_command(cmd, input_data=None):
    """
    Execute a shell command. 
    If input_data is provided, it's sent to stdin (perfect for JSON).
    """
    try:
        result = subprocess.run(
            cmd, 
            shell=True, 
            capture_output=True, 
            text=True, 
            input=input_data
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except Exception as e:
        return 1, "", str(e)


def gh_api(method, endpoint, data=None):
    """Helper to call GitHub API via CLI with JSON support."""
    json_str = json.dumps(data) if data else None
    cmd = f"gh api -X {method} {endpoint} --input -" if data else f"gh api -X {method} {endpoint}"
    return run_command(cmd, input_data=json_str)


def check_gh_installed():
    if not shutil.which("gh"):
        print("❌ GitHub CLI (gh) is not installed.")
        return False
    return True

def ensure_github_auth():
    code, _, _ = run_command("gh auth status")
    if code != 0:
        print("🔐 Not logged in. Launching GitHub CLI login...")
        os.system("gh auth login")
        code, _, _ = run_command("gh auth status")
        return code == 0
    return True

def get_github_username():
    code, out, err = run_command("gh api user --jq .login")
    return out if code == 0 else None


def setup_git():
    if not os.path.exists(".git"):
        run_command("git init")
        run_command("git branch -M main")
    
    if not os.path.exists(".gitignore"):
        content = "*\n!*.html\n!*.css\n!*.js\n!*.png\n!*.jpg\n!*.jpeg\n!*.svg\n!*.pdf\n!*.docx\n!*/"
        with open(".gitignore", "w") as f:
            f.write(content)
    return True


def enable_pages(username, repo_name):
    print("🚀 Verifying GitHub Pages configuration...")
    
    pages_endpoint = f"repos/{username}/{repo_name}/pages"
    payload = {"source": {"branch": "main", "path": "/"}}

    code, out, _ = gh_api("GET", pages_endpoint)
    
    if code == 0:
        print("📄 Pages already configured. Updating settings...")
        gh_api("PUT", pages_endpoint, data=payload)
    else:
        print("🆕 Enabling GitHub Pages for the first time...")
        time.sleep(2)
        create_code, _, create_err = gh_api("POST", pages_endpoint, data=payload)
        if create_code != 0:
            print(f"⚠️ Could not auto-enable Pages: {create_err}")
            return False

    print("⏳ Waiting for deployment...")
    for i in range(10):
        time.sleep(5)
        code, out, _ = gh_api("GET", pages_endpoint)
        if code == 0:
            try:
                data = json.loads(out)
                if data.get("html_url"):
                    print(f"🌍 LIVE URL: {data['html_url']}")
                    return True
            except: pass
        print(f"⏳ Syncing… ({i+1}/10)")
    
    return False

def deploy_to_github(repo_name):
    if not check_gh_installed() or not ensure_github_auth():
        return

    username = get_github_username()
    if not username: return
    
    setup_git()

    run_command("git add .")
    run_command('git commit -m "Auto-update via Agent"')

    code, out, _ = run_command("git remote -v")
    if "origin" not in out:
        print(f"🌐 Creating repository: {repo_name}...")
        create_cmd = f'gh repo create "{repo_name}" --public --source=. --push --confirm'
        run_command(create_cmd)
    else:
        print("🔄 Pushing updates to GitHub...")
        run_command("git push origin main")

    enable_pages(username, repo_name)     

# -------------------- LLM CALL --------------------

def llm(prompt):
    url = "https://api.mistral.ai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "mistral-medium-latest",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    }

    retries = 3

    for i in range(retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=15)

            if response.status_code == 200:
                res_json = response.json()

                if "choices" in res_json and len(res_json["choices"]) > 0:
                    return res_json["choices"][0]["message"]["content"]
                else:
                    print("⚠️ Unexpected API response:", res_json)

            else:
                print(f"⚠️ API Error (attempt {i+1}):", response.text)

        except Exception as e:
            print(f"⚠️ Request failed (attempt {i+1}):", str(e))

        time.sleep(2 ** i)

    print("❌ Failed after retries")
    return ""


def get_file_list():
    files = []
    allowed_extensions = (
        ".html", ".css",
        ".png", ".jpg", ".jpeg", ".pdf", ".docx"
    )

    for file in os.listdir():
        if file.endswith(allowed_extensions):
            files.append(file)

    return files[:50] 


def extract_code_block(text, lang):
    pattern = rf"```{lang}\n(.*?)```"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else None



def write_files(response):
    if not response.strip():
        print("⚠️ Empty response from model")
        return

    html = extract_code_block(response, "html")
    css = extract_code_block(response, "css")

    if not html:
        print("⚠️ HTML parsing failed. Raw output:\n", response)
        return

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)

    if css:
        with open("style.css", "w", encoding="utf-8") as f:
            f.write(css)
    else:
        print("ℹ️ No separate CSS block found (using inline styles)")

    print("✅ Files updated!")



def agent(user_input):
    file_list = get_file_list()

    prompt = f"""
    You are an expert frontend developer AI agent.

    Your job:
    - Understand user request
    - Either CREATE a new website OR EDIT existing one

    USER REQUEST:
    {user_input}

    AVAILABLE FILES IN DIRECTORY:
    {file_list}

    IMPORTANT RULES:

    DESIGN RULES:
    - ALWAYS use Bootstrap (CDN)
    - Make website fully responsive
    - You can add custom CSS but Bootstrap must be used
    - Keep design modern and clean

    STRICT CONTENT RULES:
    - DO NOT invent any personal information
    - DO NOT create fake projects, emails, or data
    - ONLY use information explicitly provided by the user
    - If information is missing:
        → leave placeholder text like:
        "Add your email here"
        "Add your projects here"
    - NEVER guess or assume details

    FILE USAGE RULES:
    - You may use images, PDFs, or other files ONLY if they exist above
    - Use correct relative paths (e.g., ./image.png)
    - DO NOT invent files that are not listed

    EDITING RULES:
    - If editing:
        - ONLY modify the section mentioned by user
        - Keep ALL other code EXACTLY the same
        - DO NOT reformat or restructure unrelated code

    OUTPUT RULES:
    - Always return FULL updated code
    - Include Bootstrap CDN in HTML head

    CRITICAL OUTPUT RULES:
    - DO NOT explain anything
    - DO NOT include any text outside code blocks
    - DO NOT justify your answer
    - DO NOT write sentences like "here is the updated code"

    OUTPUT FORMAT (STRICT):
    ```html
    FULL HTML CODE
    ```

    ```css
    FULL CSS CODE
    ```
    """

    response = llm(prompt)
    write_files(response)


def main():
    print("🤖 Frontend AI Agent")

    repo_name = input("Enter your portfolio repo name: ")
    print("Provide a detailed prompt for your potfolio. Mention file names like 'profile.jpg' or 'cv.pdf' to use them.")
    print("Enter push to create and deploy website.")


    while True:
        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        elif user_input.lower() == "push":
            deploy_to_github(repo_name)

        else:
            agent(user_input)


if __name__ == "__main__":
    main()


