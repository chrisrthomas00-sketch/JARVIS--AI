__version__ = "1.0.0"

import os
import re
import sqlite3
import threading
import urllib.request
import urllib.error
import json
from datetime import datetime
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.utils import platform
from kivy.core.window import Window

KV = r"""
#:import dp kivy.metrics.dp
BoxLayout:
    orientation: "vertical"
    padding: dp(16)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: (0.015, 0.035, 0.09, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: "[b]J.A.R.V.I.S[/b]\\n[color=55dfff]PERSONAL AI SYSTEM[/color]"
        markup: True
        font_size: "27sp"
        size_hint_y: None
        height: dp(82)
    Label:
        id: status
        text: "SYSTEM ONLINE • OFFLINE COMMANDS READY"
        color: (0.3, 0.9, 1, 1)
        font_size: "11sp"
        size_hint_y: None
        height: dp(24)
    ScrollView:
        do_scroll_x: False
        Label:
            id: conversation
            text: "[color=55dfff]JARVIS:[/color] Good day, Sir. Systems are ready. How may I assist you?"
            markup: True
            text_size: self.width, None
            size_hint_y: None
            height: self.texture_size[1] + dp(24)
            halign: "left"
            valign: "top"
    TextInput:
        id: user_input
        hint_text: "Type a command or question..."
        multiline: False
        size_hint_y: None
        height: dp(52)
        on_text_validate: app.send_message()
    BoxLayout:
        size_hint_y: None
        height: dp(50)
        spacing: dp(8)
        Button:
            text: "SEND"
            background_normal: ""
            background_color: (0.0, 0.45, 0.75, 1)
            on_release: app.send_message()
        Button:
            text: "SPEAK"
            background_normal: ""
            background_color: (0.0, 0.28, 0.48, 1)
            on_release: app.speak_last()
    Label:
        text: "Offline commands work without internet. AI chat needs your private server."
        font_size: "10sp"
        color: (0.55, 0.7, 0.82, 1)
        size_hint_y: None
        height: dp(26)
"""

# Set this to the HTTPS address of your own backend after deploying it.
AI_SERVER_URL = "https://YOUR-SERVER.example.com/chat"

class JarvisApp(App):
    def build(self):
        self.title = "JARVIS"
        self.last_reply = "Good day, Sir. JARVIS systems are online."
        self.db_path = os.path.join(self.user_data_dir, "jarvis.db")
        self.init_db()
        self.tts = None
        self.init_tts()
        return Builder.load_string(KV)

    def init_db(self):
        with sqlite3.connect(self.db_path) as con:
            con.execute("CREATE TABLE IF NOT EXISTS chat (id INTEGER PRIMARY KEY, role TEXT, message TEXT, created TEXT)")

    def save_chat(self, role, message):
        with sqlite3.connect(self.db_path) as con:
            con.execute("INSERT INTO chat(role,message,created) VALUES(?,?,?)",
                        (role, message, datetime.now().isoformat(timespec="seconds")))

    def add_line(self, who, message):
        safe = message.replace("&", "&amp;").replace("[", "&bl;")
        prefix = "[color=55dfff]JARVIS:[/color]" if who == "JARVIS" else "[color=ffffff]YOU:[/color]"
        self.root.ids.conversation.text += f"\\n\\n{prefix} {safe}"
        self.root.ids.conversation.height = self.root.ids.conversation.texture_size[1] + 24

    def init_tts(self):
        if platform != "android":
            return
        try:
            from jnius import autoclass, PythonJavaClass, java_method
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
            Locale = autoclass("java.util.Locale")
            app = self

            class InitListener(PythonJavaClass):
                __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
                __javacontext__ = "app"
                @java_method("(I)V")
                def onInit(self, status):
                    try:
                        app.tts.setLanguage(Locale.UK)
                        app.tts.setSpeechRate(0.88)
                    except Exception:
                        pass

            self._tts_listener = InitListener()
            self.tts = TextToSpeech(PythonActivity.mActivity, self._tts_listener)
        except Exception as e:
            print("TTS init:", e)

    def speak(self, text):
        self.last_reply = text
        if platform == "android" and self.tts:
            try:
                self.tts.speak(text, 0, None, "jarvis_utterance")
            except Exception as e:
                print("TTS:", e)

    def speak_last(self):
        self.speak(self.last_reply)

    def send_message(self):
        message = self.root.ids.user_input.text.strip()
        if not message:
            return
        self.root.ids.user_input.text = ""
        self.add_line("YOU", message)
        self.save_chat("user", message)
        answer = self.offline_command(message)
        if answer is not None:
            self.respond(answer)
        else:
            self.root.ids.status.text = "CONNECTING TO JARVIS AI..."
            threading.Thread(target=self.ask_online, args=(message,), daemon=True).start()

    def offline_command(self, message):
        q = message.lower().strip()
        if q in ("hello", "hi", "hey jarvis", "jarvis"):
            return "At your service, Sir. What would you like me to do?"
        if "time" in q:
            return "The current device time is " + datetime.now().strftime("%I:%M %p") + ", Sir."
        if "date" in q or "today" in q:
            return "Today is " + datetime.now().strftime("%A, %d %B %Y") + ", Sir."
        if "who are you" in q:
            return "I am JARVIS, your personal assistant. My offline command system is active."
        if q in ("help", "what can you do"):
            return ("Offline commands: hello, time, date, who are you, help, calculate 12 * 4. "
                    "For general questions, configure the online AI server.")
        m = re.search(r"(?:calculate|what is)\s+(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)", q)
        if m:
            a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
            if op == "/" and b == 0:
                return "Division by zero is not possible, Sir."
            result = {"+": lambda: a+b, "-": lambda: a-b, "*": lambda: a*b, "/": lambda: a/b}[op]()
            return f"The answer is {result:g}, Sir."
        if "offline" in q:
            return "Offline mode is active. I can tell the time and date, identify myself, and do basic calculations."
        return None

    def ask_online(self, message):
        try:
            if "YOUR-SERVER.example.com" in AI_SERVER_URL:
                raise RuntimeError("Online AI is not configured yet. Set AI_SERVER_URL in main.py to your backend HTTPS address.")
            payload = json.dumps({"message": message}).encode("utf-8")
            req = urllib.request.Request(AI_SERVER_URL, data=payload,
                headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=35) as response:
                data = json.loads(response.read().decode("utf-8"))
            answer = data.get("reply", "I could not understand the server response.")
        except Exception as e:
            answer = "I cannot reach the online AI service. " + str(e) + " Offline commands are still available, Sir."
        Clock.schedule_once(lambda dt: self.respond(answer), 0)

    def respond(self, answer):
        self.root.ids.status.text = "SYSTEM ONLINE • READY"
        self.add_line("JARVIS", answer)
        self.save_chat("assistant", answer)
        self.speak(answer)

    def on_stop(self):
        try:
            if self.tts:
                self.tts.shutdown()
        except Exception:
            pass

if __name__ == "__main__":
    JarvisApp().run()
