
import torch

from wenet.utils.context_graph import ContextGraph
from app.services.stt.wenet_service import WeNetSTT


service = WeNetSTT(device="cpu")
model = service.load_model()

model.eval()

audio_path = "tests/4.wav"

context_path = (
    service.model_dir.parent / "context_words.txt"
)

# Load symbol table
symbol_table = model.tokenizer.symbol_table

# Create vocabulary context graph
context_graph = ContextGraph(
    context_list_path=str(context_path),
    symbol_table=symbol_table,
    bpe_model=str(
        service.model_dir / "train_xl_unigram5000.model"
    ),
    context_score=1.0,
)

with torch.inference_mode():

    speech = service.compute_feature(audio_path).to("cpu")
    speech_lengths = torch.tensor([speech.size(0)])
    speech = speech.unsqueeze(0)

    for score in [1.0, 2.0, 3.0]:

        context_graph = ContextGraph(
            context_list_path=str(context_path),
            symbol_table=model.tokenizer.symbol_table,
            bpe_model=str(
                service.model_dir / "train_xl_unigram5000.model"
            ),
            context_score=score,
        )

        results = model.decode(
            ["attention_rescoring"],
            speech,
            speech_lengths,
            beam_size=10,
            ctc_weight=0.3,
            reverse_weight=0.3,
            context_graph=context_graph,
        )

        result = results["attention_rescoring"][0]

        text = model.tokenizer.detokenize(
            result.tokens
        )[0]

        print(f"\n========== CONTEXT SCORE {score} ==========")
        print(text)
        print("Confidence:", result.confidence)
