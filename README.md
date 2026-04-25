# Frontend AI Agent with GitHub Auto-Deploy

This project is a **command-line AI-powered frontend generator and editor** that creates, updates, and deploys websites directly to GitHub Pages using natural language. It combines:

* An AI model (Mistral API) for generating frontend code
* GitHub CLI (`gh`) for repository management and deployment
* Automated workflows for editing and publishing websites
  
---
## User Guide

Follow these steps to get the agent up and running:

- Clone this repository into your local directory.
- Create a virtual environment: python -m venv venv
- Activate the virtual environment: ./venv/Scripts/activate
- Install the required dependencies: pip install -r requirements.txt
- Visit the Mistral AI website and generate your free API key.
- Replace the placeholder in the script with your API key.
- Run the agent: python agent.py
- Enter a prompt describing the website you want to create or modify.
- When you're ready to deploy, type: push

This will automatically push your code to GitHub and deploy your website live.

---

## Features

* **AI Website Generator**

  * Create full responsive websites using simple prompts
  * Edit existing sites without breaking unrelated code

* **Modern Frontend Design**

  * Always uses Bootstrap (via CDN)
  * Clean, responsive UI by default

* **Smart File Handling**

  * Detects available assets (images, PDFs, etc.)
  * Prevents use of non-existent files

* **Safe Content Rules**

  * No fake personal data or assumptions
  * Uses placeholders when information is missing

* **One-Command Deployment**

  * Automatically creates GitHub repo
  * Pushes code
  * Enables GitHub Pages
  * Outputs live website URL
 
---

## License

This project is open-source and free to use.

---
