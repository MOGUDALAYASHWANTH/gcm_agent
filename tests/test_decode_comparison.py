
import torch

from app.services.stt.wenet_service import WeNetSTT

service = WeNetSTT(device="cpu")
model = service.load_model()
model.eval()

audio_path = "tests/3.wav"

with torch.inference_mode():
    # Extract features once
    speech = service.compute_feature(audio_path)
    speech = speech.to("cpu")

    speech_lengths = torch.tensor([speech.size(0)])
    speech = speech.unsqueeze(0)

    print("Default decoding method:", model.default_decode_method)

    # Test 1: Existing default configuration
    default_results = model.decode(
        [model.default_decode_method],
        speech,
        speech_lengths
    )

    default_result = default_results[
        model.default_decode_method
    ][0]

    default_text = model.tokenizer.detokenize(
        default_result.tokens
    )[0]

    print("\n========== DEFAULT RESULT ==========")
    print(default_text)

    # Test 2: Attention rescoring with tuned parameters
    tuned_results = model.decode(
        ["attention_rescoring"],
        speech,
        speech_lengths,
        beam_size=10,
        ctc_weight=0.3,
        reverse_weight=0.3
    )

    tuned_result = tuned_results[
        "attention_rescoring"
    ][0]

    tuned_text = model.tokenizer.detokenize(
        tuned_result.tokens
    )[0]

    print("\n========== TUNED RESULT ==========")
    print(tuned_text)

    print("\n========== COMPARISON COMPLETE ==========")
