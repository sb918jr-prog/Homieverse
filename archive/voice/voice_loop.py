import asyncio
import sounddevice as sd
import numpy as np
import edge_tts
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000
CHANNELS = 1

# -----------------------------
# 1. TEXT-TO-SPEECH (edge-tts)
# -----------------------------
async def speak(text, voice="en-US-GuyNeural", rate="+0%"):
    if not text:
        return
    tts = edge_tts.Communicate(text, voice=voice, rate=rate)
    async for _ in tts.stream():
        pass  # audio auto-streams


# -----------------------------
# 2. LLM CALL (placeholder)
# -----------------------------
def call_llm(prompt: str) -> str:
    """
    Replace this with your actual LLM call.
    For now, it just echoes back.
    """
    return f"You said: {prompt}"


# -----------------------------
# 3. SPEECH-TO-TEXT (Whisper)
# -----------------------------
class Listener:
    def __init__(self):
        print("[Whisper] Loading model...")
        self.model = WhisperModel("small", device="cpu", compute_type="int8")
        print("[Whisper] Ready.")

        self.recording = False
        self.audio_buffer = []

    def audio_callback(self, indata, frames, time_info, status):
        if self.recording:
            self.audio_buffer.append(indata.copy())

    async def listen_once(self):
        """Record until silence or key release."""
        self.audio_buffer = []
        self.recording = True

        print("[Listener] Listening...")

        stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            callback=self.audio_callback
        )
        stream.start()

        # Record for 4 seconds (simple demo)
        await asyncio.sleep(4)

        self.recording = False
        stream.stop()
        stream.close()

        audio = np.concatenate(self.audio_buffer, axis=0).flatten()

        print("[Whisper] Transcribing...")
        segments, _ = self.model.transcribe(audio, language="en")

        text = " ".join(seg.text.strip() for seg in segments).strip()
        return text if text else "(no speech detected)"


# -----------------------------
# 4. MAIN CONVERSATION LOOP
# -----------------------------
async def main():
    listener = Listener()

    print("\n=== Homieverse Voice Mode ===")
    print("Speak after the beep. Ctrl+C to exit.\n")

    while True:
        print("🎤  Listening...")
        heard = await listener.listen_once()
        print(f"[You] {heard}")

        reply = call_llm(heard)
        print(f"[Homieverse] {reply}")

        await speak(reply)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[System] Voice loop ended.")
