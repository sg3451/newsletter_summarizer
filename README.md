🔬 Biomedical AI Intelligence System

This system automatically scrapes and summarizes the latest biomedical AI news from sources like TLDR AI, The Batch, and Doctor Penguin. It utilizes Claude Haiku 4.5 and Gemini 2.5 Flash-Lite to generate precise 75-word scientific summaries.
🚀 Getting Started
1. Prerequisites

Ensure you have Python 3.9+ installed. It is recommended to use a Conda environment:
Bash

conda create -n bio-ai python=3.10
conda activate bio-ai

2. Installation

Install all required dependencies using the requirements.txt file:
Bash

pip install -r requirements.txt

3. Configuration

Create a file named .env in the root directory (this file is ignored by Git for security). Add your API keys as follows:
Plaintext

ANTHROPIC_API_KEY=your_anthropic_key_here
GOOGLE_API_KEY=your_google_key_here

4. Running the App

Launch the Streamlit interface with the following command:
Bash

streamlit run gemini_newsletter_summarizer_app.py

#Guide to re-running script in future:

The "Next Month" Workflow (3 Steps)

    Open VS Code: Open your AI_Newsletter_App folder.

    Activate your Environment: Open the terminal in VS Code and type:
    Bash

    conda activate ai_news_env

    Launch the App: Type:
    Bash

    streamlit run app.py

Pro-Tip: The "Update" Command

While you don't need to reinstall, AI libraries (like anthropic) move fast. If you come back in a few months and the script feels "buggy," just run this one command in your terminal to get the latest features:
Bash

pip install --upgrade anthropic streamlit

🛠️ Features

    Dual-Model Support: Choose between high-efficiency models from Anthropic and Google.

    Automated Scraping: Pulls recent issues based on a user-selected date range.

    Tab-Delimited Export: Download summaries in a format ready for Excel or other research logs.

    Health Check: Built-in verification to ensure your API connections are active.

📁 Project Structure

    app.py: The main Streamlit application script.

    requirements.txt: List of Python dependencies.

    .gitignore: Prevents sensitive .env files from being shared.

    .env: Your local, private API credentials (do not share).