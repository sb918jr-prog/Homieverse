# HOMIEVERSEOS — INSTALL GUIDE

Welcome to the HomieverseOS preview build.  
Follow these steps to install everything cleanly.

---

## 1. Install Python
You need Python 3.10 or higher.

Download it here:
https://www.python.org/downloads/

Make sure to check:
[✔] Add Python to PATH

---

## 2. Install Ollama (Required for Voice Mode + AI Conversation)

HomieverseOS uses a local AI model for conversation.  
You MUST install Ollama before running voice mode or any LLM features.

1. Download Ollama:
   https://ollama.com/download

2. Install it (takes ~30 seconds)

3. After install, open a terminal and run:
   ollama run llama3.1

This downloads the model and starts the local AI server.

---

## 3. Run the HomieverseOS Installer

### Windows:
Double‑click:
install.bat

### Mac/Linux:
Run:
bash install.sh

This installs dependencies and sets up the environment.

---

## 4. First Run

Start the system with:
python homieverse.py

You should see the boot sequence and the demo task.

---

## 5. Voice Mode (Optional)

After Ollama is installed and running, launch voice mode with:
homie voice

This activates:
- Whisper speech‑to‑text
- Ollama LLM
- edge‑tts voice output

---

## 6. Troubleshooting

If anything breaks:

1. Delete the `.cache/` folder  
2. Re‑run the installer  
3. Make sure Ollama is running  
4. Make sure Python is installed  
5. Try the demo again:
   homie demo

---

You're ready to explore the Homieverse.
