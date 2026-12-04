# JARVIS Android Starter

This is a starter Android app, not a finished always-listening Iron Man system.

## What works in this starter
- Futuristic Kivy chat interface
- Offline greeting, time, date, identity, help and basic arithmetic commands
- Local SQLite chat history
- Android system text-to-speech configured for English (UK), if the phone has that voice installed
- Optional online AI through a separate private HTTPS backend

## Important limitations
- This starter does not yet implement a wake word or microphone speech recognition.
- "Deep British" depends on the installed Android TTS engine and available en-GB voice. Install/select an English (UK) voice in Android Text-to-speech settings.
- Online AI requires you to deploy backend.py on a secure HTTPS server and set AI_SERVER_URL in main.py.
- Never put an API key inside the APK. The backend keeps it in an environment variable.
- Phone actions (calls, messages, changing settings, smart-home control) are not included; each needs explicit Android permissions and confirmation.

## Test on a computer first
Install Python 3.10+ and Kivy, then:
    pip install kivy
    python main.py

The TTS part only runs on Android; on a computer the app remains text-based.

## Build an APK (Ubuntu or WSL2)
Install dependencies:
    sudo apt update
    sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-virtualenv \
      autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
      libtinfo6 cmake libffi-dev libssl-dev

Create and activate a virtual environment:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install --upgrade pip setuptools wheel
    pip install buildozer

From this folder:
    buildozer android debug

The first build downloads the Android SDK/NDK and can take a while. The APK is placed in bin/.

Copy the APK to your Android phone, open it, and allow installation from that source if Android asks. Only install APKs you built or otherwise trust.

## Online AI backend
On a trusted server:
    pip install flask requests
    export OPENAI_API_KEY="YOUR_API_KEY"
    python backend.py

For real use, deploy behind HTTPS with a production server and authentication/rate limits. Then change AI_SERVER_URL in main.py to:
    https://your-domain.example/chat

Do not expose the Flask development server directly to the public internet.

## Offline commands
- hello
- time
- date
- who are you
- help
- calculate 12 * 4

You can type these in the app. Android keyboard voice typing may also be used if enabled on the phone.
