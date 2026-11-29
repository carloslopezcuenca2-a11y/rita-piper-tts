import io
import json
import os
import wave
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from piper import PiperVoice, SynthesisConfig

MODEL_PATH = os.environ.get(
    "PIPER_MODEL",
    "/app/voices/es_ES-sharvard-medium.onnx"
)

API_KEY = os.environ.get("TTS_API_KEY", "")

SPEAKER_ID = 1

print("Cargando voz de Rita...", flush=True)
voice = PiperVoice.load(MODEL_PATH)
print("Voz Sharvard cargada correctamente.", flush=True)


class RitaHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        received = self.headers.get("X-API-Key", "")
        return bool(API_KEY) and hmac.compare_digest(
            received, API_KEY
        )

    def do_GET(self):
        if urlsplit(self.path).path == "/health":
            self.send_json(200, {
                "status": "online",
                "assistant": "Rita",
                "voice": "es_ES-sharvard-medium",
                "speaker": "F"
            })
        else:
            self.send_json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if urlsplit(self.path).path != "/tts":
            self.send_json(404, {"error": "Ruta no encontrada"})
            return

        if not self.authorized():
            self.send_json(403, {"error": "Acceso no autorizado"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0 or length > 10000:
                self.send_json(400, {"error": "Tamaño de petición no válido"})
                return

            body = json.loads(self.rfile.read(length))
            text = body.get("text", "").strip()

            if not text or len(text) > 2000:
                self.send_json(400, {"error": "Texto vacío o demasiado largo"})
                return


            buffer = io.BytesIO()

            with wave.open(buffer, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(voice.config.sample_rate)

                voice.synthesize_wav(
                    text,
                    wav_file,
                    syn_config=SynthesisConfig(speaker_id=SPEAKER_ID),
                    set_wav_format=False
                )

            audio = buffer.getvalue()

            if len(audio) <= 44:
                raise RuntimeError("Piper no ha generado muestras de audio")

            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(audio)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(audio)

            print(
                "Audio generado:",
                len(audio),
                "bytes",
                flush=True
            )


        except Exception as error:
            print("Error TTS:", str(error), flush=True)
            self.send_json(500, {"error": "Error generando audio"})

    def log_message(self, format, *args):
        print(format % args, flush=True)


port = int(os.environ.get("PORT", "10000"))

server = ThreadingHTTPServer(("0.0.0.0", port), RitaHandler)

print("Servidor Rita TTS escuchando en puerto", port, flush=True)

server.serve_forever()
