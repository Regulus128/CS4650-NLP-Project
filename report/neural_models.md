# Related Work and Methods — Neural Models (R2)

## Related Work

Many reading comprehension questions require more than just finding an answer in a passage. Dua et al. (2019) introduced DROP, a dataset that includes questions involving counting, comparison, and arithmetic. They also introduced NAQANet, which extends QANet to handle numerical answers. Ran et al. (2019) proposed NumNet, which uses a graph neural network to understand relationships between numbers. Geva et al. (2020) developed GenBERT, which uses synthetic numerical reasoning examples during pretraining to improve performance on tasks like DROP. These studies are relevant to our project because we also want to see whether giving a model more structured numerical information helps it answer questions.

Other studies focus on using programs to perform calculations instead of having the language model do the math itself. The Neural Symbolic Reader (NeRd) uses a neural reader and generates symbolic programs that can be executed to find answers (Chen et al., 2020). PAL (Gao et al., 2023) and Program of Thoughts (Chen et al., 2023) follow a similar approach by separating reasoning from computation. Our project uses a similar idea, but we focus specifically on NFL game summaries. Instead of having a model generate programs, we extract scoring events and use rules to perform calculations in System C.

We chose T5 (Raffel et al., 2020) for Systems A and B because it treats NLP tasks as text-to-text problems. Both systems use the original T5-base model and the same training settings. The main difference is that System B receives extracted events in addition to the question and passage. This allows us to compare the two systems and see whether the extra information helps. System C takes a different approach by performing numerical operations directly and using System A when it cannot answer a question.

## Methods: Neural Models

### System A — Direct question answering

For System A, we fine-tuned a pretrained T5-base encoder-decoder model using the question and the NFL game summary as input. The input format is `question: {question} context: {passage}`. We use the first reference answer as the training target. If an answer contains multiple spans, we separate them with ` ; `. When generating predictions, we split the model's output by semicolons to recover the individual answer spans.

### System B — Event-augmented question answering

System B uses the same pretrained T5-base model as System A, but we train it separately with additional information from the v1 event extractor. The input format is `question: {question} events: {serialized_records} context: {passage}`. We put the event records before the passage so that when an input is longer than 512 tokens, the end of the passage is cut off first. We kept the answer targets and training settings the same as System A so we could compare the effect of adding event information. Unlike System C, System B still generates answers directly and does not perform explicit arithmetic operations.

### Training and inference

We trained both models on the NFL subset of DROP, which contains 37,432 training questions and 4,146 internal development questions. The data was split by passage so that questions from the same passage would stay together. We used Hugging Face's Seq2SeqTrainer with token-level cross-entropy loss and the AdamW optimizer. All training was done on an NVIDIA GeForce RTX 5070.

Both models were trained for three epochs with a learning rate of 1e-4 and a batch size of 4. We used eight gradient accumulation steps to get an effective batch size of 32. We also used BF16 mixed precision, gradient checkpointing, and a random seed of 42. The maximum input length was 512 tokens, and the maximum training target length was 32 tokens. Before starting full training, we ran a one-epoch smoke test for System A using 1,000 training questions and 128 development questions to make sure everything worked.

After each epoch, we evaluated the models on the internal development set using the official DROP Exact Match (EM) and F1 metrics, taking all available reference answers into account. We saved the checkpoint with the highest development F1 score. For both models, the best checkpoint was from the third epoch (step 3510). To generate predictions, we used beam search with four beams and a maximum of 32 new tokens.

We have not used the held-out test set for model selection. Final test predictions will be generated after the team freezes the experiment. System B was trained using the v1 extracted records. If the final extractor changes substantially, we will follow the project plan by generating development predictions with the updated records without retraining the model and documenting the change.

## Internal development results (pre-freeze)

The table below shows the development scores from the best checkpoint of each model. These are not final test scores. R1 also scored the delivered prediction files on all 4,146 internal-dev questions. System A scored 45.273 EM and 49.684 F1, and System B scored 45.297 EM and 49.765 F1. Use these file-based scores for comparisons with the router.

| Metric | System A | System B |
|---|---:|---:|
| Exact match (%) | 45.369 | 45.321 |
| F1 (%) | 49.781 | 49.776 |
| Training input truncation (%) | 13.75 | 20.86 |
| Development input truncation (%) | 15.61 | 28.32 |
| Best checkpoint | `checkpoints/A/best` | `checkpoints/B/best` |

Both models performed almost identically on the development set. Adding the extracted events did not lead to a noticeable improvement in overall EM or F1. One possible reason is that System B has longer inputs because of the extra event information. Around 28.32% of its development inputs were truncated compared to 15.61% for System A, a difference of about 12.72 percentage points using the unrounded rates. This means some useful information from the original passage may have been cut off. However, we cannot conclude that truncation caused the difference in performance based on these results alone. It would be useful to compare the models on different types of questions, such as counting, comparison, and arithmetic, to see whether System B performs better on specific types of numerical reasoning questions.

## References

- Dua, D., et al. (2019). DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs. NAACL-HLT. https://aclanthology.org/N19-1246/
- Ran, Q., et al. (2019). NumNet: Machine Reading Comprehension with Numerical Reasoning. EMNLP-IJCNLP. https://aclanthology.org/D19-1251/
- Geva, M., Gupta, A., and Berant, J. (2020). Injecting Numerical Reasoning Skills into Language Models. ACL. https://aclanthology.org/2020.acl-main.89/
- Chen, X., et al. (2020). Neural Symbolic Reader: Scalable Integration of Distributed and Symbolic Representations for Reading Comprehension. ICLR. https://openreview.net/forum?id=ryxjnREFwH
- Gao, L., et al. (2023). PAL: Program-aided Language Models. ICML. https://proceedings.mlr.press/v202/gao23f.html
- Chen, W., Ma, X., Wang, X., and Cohen, W. W. (2023). Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks. TMLR. https://openreview.net/forum?id=YfZ4ZPt8zd
- Raffel, C., et al. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 21(140), 1–67. https://www.jmlr.org/papers/v21/20-074.html
