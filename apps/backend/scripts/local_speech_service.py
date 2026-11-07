"""Local demo service: Pocket 7M synthesis proxy.

Run with Python in Debian, after starting Pocket:
  RAYON_NUM_THREADS=3 /home/giap/bench-light-tts/pocket-tts-3.3.0-x86_64-unknown-linux-gnu/pocket-tts serve --host 127.0.0.1 --port 18765 --language english_7m_2026-10
  /home/giap/bench-stt/runtime/bin/python apps/backend/scripts/local_speech_service.py
"""
from __future__ import annotations

import io
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse
import urllib.request
import wave


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 5 * 1024 * 1024:
                raise ValueError("Invalid request size")
            data = self.rfile.read(length)
            if self.path == "/tts":
                form = urllib.parse.urlencode({"text": data.decode("utf-8")}).encode()
                with urllib.request.urlopen("http://127.0.0.1:18765/tts", data=form, timeout=120) as response:
                    audio = response.read()
                # Pocket streams a WAV with an indefinite length; finalize it for browser playback.
                with wave.open(io.BytesIO(audio), "rb") as source:
                    params, frames = source.getparams(), source.readframes(source.getnframes())
                output = io.BytesIO()
                with wave.open(output, "wb") as target:
                    target.setparams(params)
                    target.writeframes(frames)
                result, content_type = output.getvalue(), "audio/wav"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(result)))
            self.end_headers()
            self.wfile.write(result)
        except Exception as exc:
            self.send_error(500, str(exc))


if __name__ == "__main__":
    # Bind explicitly for the local Docker bridge only when required.
    HTTPServer((os.environ.get("VOICE_SPEECH_HOST", "127.0.0.1"), 18766), Handler).serve_forever()
