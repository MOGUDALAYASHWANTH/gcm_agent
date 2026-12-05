
# # import json

# # from fastapi import APIRouter, WebSocket, WebSocketDisconnect
# # from starlette.concurrency import run_in_threadpool

# # from app.api.v1.stt import stt_service
# # # from app.services.stt.streaming_service import WeNetStreamingSession

# # from app.services.stt.sherpa_service import (
# #     SherpaStreamingSession,
# # )
# # router = APIRouter(tags=["Streaming Speech-to-Text"])



# # @router.websocket("/stt/stream")
# # async def stream_transcription(websocket: WebSocket):
# #     await websocket.accept()

# #     session = None

# #     try:
# #         # session = WeNetStreamingSession(stt_service)
# #         session = SherpaStreamingSession(stt_service)

# #         await websocket.send_json({
# #             "type": "ready",
# #             "message": "Streaming ASR session started.",
# #             "sample_rate": 16000,
# #             "format": "pcm_s16le",
# #             "channels": 1,
# #         })

# #         while True:
# #             message = await websocket.receive()

# #             audio_bytes = message.get("bytes")
# #             text_message = message.get("text")

# #             if audio_bytes is not None:
# #                 partial_text = await run_in_threadpool(
# #                     session.push_pcm,
# #                     audio_bytes,
# #                 )

# #                 if partial_text is not None:
# #                     await websocket.send_json({
# #                         "type": "partial",
# #                         "text": partial_text,
# #                     })

# #             elif text_message is not None:
# #                 try:
# #                     command = json.loads(text_message)
# #                 except json.JSONDecodeError:
# #                     await websocket.send_json({
# #                         "type": "error",
# #                         "message": "Invalid JSON command.",
# #                     })
# #                     continue

# #                 if command.get("type") == "end":
# #                     final_text = await run_in_threadpool(
# #                         session.finish
# #                     )

# #                     await websocket.send_json({
# #                         "type": "final",
# #                         "text": final_text,
# #                     })

# #                     break

# #     except WebSocketDisconnect:
# #         print("Streaming ASR client disconnected.")

# #     except Exception as exc:
# #         print(f"Streaming ASR error: {exc}")

# #         try:
# #             await websocket.send_json({
# #                 "type": "error",
# #                 "message": str(exc),
# #             })
# #         except Exception:
# #             pass

# #     finally:
# #         if session is not None:
# #             session.closed = True

# #         try:
# #             await websocket.close()
# #         except Exception:
# #             pass










# import json
# import logging

# from fastapi import APIRouter, WebSocket
# from starlette.concurrency import run_in_threadpool
# from starlette.websockets import WebSocketDisconnect

# from app.api.v1.stt import stt_service
# from app.services.stt.sherpa_service import SherpaStreamingSession

# router = APIRouter()
# logger = logging.getLogger(__name__)


# @router.websocket("/stt/stream")
# async def stream_stt(websocket: WebSocket):
#     await websocket.accept()

#     session = None

#     try:
#         session = SherpaStreamingSession(stt_service)

#         await websocket.send_json({
#             "type": "ready",
#             "message": "Sherpa streaming session started.",
#             "sample_rate": 16000,
#             "format": "pcm_s16le",
#             "channels": 1,
#         })

#         while True:
#             message = await websocket.receive()

#             if message["type"] == "websocket.disconnect":
#                 break

#             audio_bytes = message.get("bytes")

#             if audio_bytes is not None:
#                 partial_text = await run_in_threadpool(
#                     session.push_pcm,
#                     audio_bytes,
#                 )

#                 if partial_text is not None:
#                     await websocket.send_json({
#                         "type": "partial",
#                         "text": partial_text,
#                     })

#                 continue

#             text_message = message.get("text")

#             if text_message is None:
#                 continue

#             try:
#                 command = json.loads(text_message)
#             except json.JSONDecodeError:
#                 await websocket.send_json({
#                     "type": "error",
#                     "message": "Invalid JSON command.",
#                 })
#                 continue

#             if command.get("type") == "end":
#                 final_text = await run_in_threadpool(
#                     session.finish
#                 )

#                 await websocket.send_json({
#                     "type": "final",
#                     "text": final_text,
#                 })

#                 break

#     except WebSocketDisconnect:
#         logger.info("Streaming client disconnected.")

#     except Exception:
#         logger.exception("Sherpa streaming ASR failed.")

#         try:
#             await websocket.send_json({
#                 "type": "error",
#                 "message": "Speech recognition failed.",
#             })
#         except Exception:
#             pass

#     finally:
#         if session is not None:
#             session.closed = True




# import json
# import logging
# import tempfile
# import wave

# from pathlib import Path

# from fastapi import APIRouter, WebSocket
# from starlette.concurrency import run_in_threadpool
# from starlette.websockets import WebSocketDisconnect

# from app.api.v1.stt import stt_service, whisper_service
# from app.services.stt.sherpa_service import SherpaStreamingSession

# router = APIRouter()
# logger = logging.getLogger(__name__)

# SAMPLE_RATE = 16000
# MAX_RECORDING_SECONDS = 300
# MAX_AUDIO_BYTES = SAMPLE_RATE * 2 * MAX_RECORDING_SECONDS

# # @router.websocket("/stream-test")
# # async def websocket_stream_test(websocket: WebSocket):
# #     await websocket.accept()
# #     await websocket.send_text("STT router WebSocket works")
#     # await websocket.close()
# @router.websocket("/stt/stream")
# async def stream_stt(websocket):
#     print("DEBUG 1: STT WebSocket handler entered")
#     await websocket.accept()
#     print("DEBUG 2: WebSocket accepted")

#     session = None
#     audio_buffer = bytearray()

#     try:
#         print("DEBUG 3: Creating Sherpa streaming session")
#         session = SherpaStreamingSession(stt_service)

#         await websocket.send_json({
#             "type": "ready",
#             "message": "Speech recognition started.",
#             "sample_rate": SAMPLE_RATE,
#             "format": "pcm_s16le",
#             "channels": 1,
#         })

#         while True:
#             message = await websocket.receive()

#             if message["type"] == "websocket.disconnect":
#                 break

#             audio_bytes = message.get("bytes")

#             if audio_bytes is not None:

#                 if len(audio_buffer) + len(audio_bytes) > MAX_AUDIO_BYTES:
#                     await websocket.send_json({
#                         "type": "error",
#                         "message": "Maximum recording duration is 5 minutes.",
#                     })
#                     break

#                 # Live transcription with Sherpa.
#                 partial_text = await run_in_threadpool(
#                     session.push_pcm,
#                     audio_bytes,
#                 )

#                 audio_buffer.extend(audio_bytes)

#                 if partial_text is not None:
#                     await websocket.send_json({
#                         "type": "partial",
#                         "text": partial_text,
#                     })

#                 continue

#             text_message = message.get("text")

#             if text_message is None:
#                 continue

#             try:
#                 command = json.loads(text_message)
#             except json.JSONDecodeError:
#                 await websocket.send_json({
#                     "type": "error",
#                     "message": "Invalid JSON command.",
#                 })
#                 continue

#             if command.get("type") == "end":

#                 # First finish Sherpa transcription.
#                 try:
#                     final_text = await run_in_threadpool(
#                         session.finish
#                     )
#                 except Exception:
#                     logger.exception("Sherpa final transcription failed.")
#                     final_text = ""

#                 # Then prepare the complete recording as a WAV file.
#                 temp_path = None

#                 try:
#                     if audio_buffer:

#                         with tempfile.NamedTemporaryFile(
#                             delete=False,
#                             suffix=".wav",
#                         ) as temp:
#                             temp_path = temp.name

#                         with wave.open(temp_path, "wb") as wav:
#                             wav.setnchannels(1)
#                             wav.setsampwidth(2)
#                             wav.setframerate(SAMPLE_RATE)
#                             wav.writeframes(audio_buffer)

#                         # Final transcription with Whisper.
#                         whisper_text = await run_in_threadpool(
#                             whisper_service.transcribe,
#                             temp_path,
#                         )

#                         if whisper_text and whisper_text.strip():
#                             final_text = whisper_text.strip()
#                             logger.info("Final transcript generated by Whisper.")

#                 except Exception:
#                     logger.exception(
#                         "Whisper failed. Using Sherpa transcript as fallback."
#                     )

#                 finally:
#                     if temp_path:
#                         Path(temp_path).unlink(missing_ok=True)

#                 await websocket.send_json({
#                     "type": "final",
#                     "text": final_text,
#                 })

#                 break

#     except WebSocketDisconnect:
#         logger.info("Streaming client disconnected.")

#     except Exception:
#         logger.exception("Streaming ASR failed.")

#         try:
#             await websocket.send_json({
#                 "type": "error",
#                 "message": "Speech recognition failed.",
#             })
#         except Exception:
#             pass

#     finally:
#         if session is not None:
#             session.closed = True

#         try:
#             await websocket.close()
#         except Exception:
#             pass





import json
import logging
import tempfile
import wave
from pathlib import Path

from fastapi import APIRouter, WebSocket
from starlette.concurrency import run_in_threadpool
from starlette.websockets import WebSocketDisconnect

from app.api.v1.stt import stt_service, whisper_service
from app.services.stt.sherpa_service import SherpaStreamingSession

router = APIRouter()
logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MAX_RECORDING_SECONDS = 300
MAX_AUDIO_BYTES = SAMPLE_RATE * 2 * MAX_RECORDING_SECONDS


@router.websocket("/stt/stream")
async def stream_stt(websocket: WebSocket):   # <-- FIX: type annotation added
    await websocket.accept()
    logger.info("STT WebSocket accepted")

    session = None
    audio_buffer = bytearray()

    try:
        session = SherpaStreamingSession(stt_service)

        await websocket.send_json({
            "type": "ready",
            "message": "Speech recognition started.",
            "sample_rate": SAMPLE_RATE,
            "format": "pcm_s16le",
            "channels": 1,
        })

        while True:
            message = await websocket.receive()

            if message["type"] == "websocket.disconnect":
                break

            audio_bytes = message.get("bytes")

            if audio_bytes is not None:
                if len(audio_buffer) + len(audio_bytes) > MAX_AUDIO_BYTES:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Maximum recording duration is 5 minutes.",
                    })
                    break

                # Live transcription with Sherpa
                partial_text = await run_in_threadpool(
                    session.push_pcm, audio_bytes
                )
                audio_buffer.extend(audio_bytes)

                if partial_text is not None:
                    await websocket.send_json({
                        "type": "partial",
                        "text": partial_text,
                    })
                continue

            text_message = message.get("text")
            if text_message is None:
                continue

            try:
                command = json.loads(text_message)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON command.",
                })
                continue

            if command.get("type") == "end":
                # 1) Finish Sherpa transcription (fallback result)
                try:
                    final_text = await run_in_threadpool(session.finish)
                except Exception:
                    logger.exception("Sherpa final transcription failed.")
                    final_text = ""

                # 2) Final, more accurate pass with Whisper
                temp_path = None
                try:
                    if audio_buffer:
                        with tempfile.NamedTemporaryFile(
                            delete=False, suffix=".wav"
                        ) as temp:
                            temp_path = temp.name

                        with wave.open(temp_path, "wb") as wav:
                            wav.setnchannels(1)
                            wav.setsampwidth(2)
                            wav.setframerate(SAMPLE_RATE)
                            wav.writeframes(bytes(audio_buffer))

                        whisper_text = await run_in_threadpool(
                            whisper_service.transcribe, temp_path
                        )

                        if whisper_text and whisper_text.strip():
                            final_text = whisper_text.strip()
                            logger.info("Final transcript generated by Whisper.")
                except Exception:
                    logger.exception(
                        "Whisper failed. Using Sherpa transcript as fallback."
                    )
                finally:
                    if temp_path:
                        Path(temp_path).unlink(missing_ok=True)

                await websocket.send_json({
                    "type": "final",
                    "text": final_text,
                })
                break

    except WebSocketDisconnect:
        logger.info("Streaming client disconnected.")

    except Exception:
        logger.exception("Streaming ASR failed.")
        try:
            await websocket.send_json({
                "type": "error",
                "message": "Speech recognition failed.",
            })
        except Exception:
            pass

    finally:
        if session is not None:
            session.closed = True
        try:
            await websocket.close()
        except Exception:
            pass