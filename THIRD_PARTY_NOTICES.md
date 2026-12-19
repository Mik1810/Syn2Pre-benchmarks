# Third-party data, software and images

This repository redistributes some material created by others. Each item keeps its original licence and terms; nothing in this repository changes them. The list below gives the source, the licence and what was changed.

## Datasets

| Experiment | Files | Source | Licence | Changes |
| --- | --- | --- | --- | --- |
| 02 · 8×8 digits | notebook/data/02_digits (split.csv, source.txt) | [UCI Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits), E. Alpaydin and C. Kaynak (1998), via scikit-learn `load_digits` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Train, validation and test split; shifted and masked copies |
| 02 · MNIST | notebook/data/02_digits/mnist/mnist.npz | [MNIST](https://storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz), Y. LeCun, C. Cortes and C. J. C. Burges, Keras archive | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | None to the archive; shifted test images are generated at run time |
| 05 · Cats and dogs | notebook/data/05_cats_and_dogs (photos.npz, samples.npz, labels.npy, split.json) | [Oxford-IIIT Pet Dataset](https://www.robots.ox.ac.uk/~vgg/data/pets/), O. M. Parkhi, A. Vedaldi, A. Zisserman and C. V. Jawahar, *Cats and Dogs*, CVPR 2012 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); the copyright of each image stays with its owner | 3,360 photos resized to 32 × 32 and 64 × 64 pixels; these derived arrays are shared under the same licence |
| 11 · Sentence retrieval, 12 · Minimal pairs | notebook/data/11_translation, notebook/data/12_minimal_pairs/train.csv | [Tatoeba](https://tatoeba.org/) sentence pairs by the Tatoeba contributors, via [ManyThings](https://www.manythings.org/anki/) | [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/) | Italian–English pairs split into training, validation and test sets (Homework 3 split) |

The other inputs in notebook/data (experiments 01, 03, 04, 06–09 and 13, and the 100 Italian minimal pairs in 12) were generated for this project. Experiment 10 stores the prompts written for this project and the replies of Gemma 4 E4B and Qwen3.5 9B in notebook/data/10_chatbot; those models are governed by their own terms (Gemma Terms of Use, Apache 2.0 for Qwen).

## Software

| Path | Content | Terms |
| --- | --- | --- |
| engines/school04 | Syn²Pre School 04 modules, unmodified (authorship and version in RELEASE.json) | © Pasquale Caianiello. No licence file was supplied with the release. It is included only so that the benchmarks can be reproduced; this repository grants no licence to it. |
| engines/core3_lf3 | Syn²Pre Core 3 LF3 distribution, unmodified (file list in CORE3_LF3_SHA256SUMS) | Same as above |

Python packages are installed from requirements.txt and are not redistributed.

## Images in the slides

| File | Source | Licence | Changes |
| --- | --- | --- | --- |
| slides/source/figure/ferrari-cut.png | [2012 Ferrari 458 Italia](https://commons.wikimedia.org/wiki/File:2012_Ferrari_458_Italia_red.jpg) by Calreyn88 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Cut out from the background |
| slides/source/figure/panda-cut.png | [1989 Fiat Panda Sisley 4X4](https://commons.wikimedia.org/wiki/File:1989_Fiat_Panda_Sisley_4X4_1.0.jpg) by Vauxford | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Cut out from the background; shared under the same licence |
| slides/source/figure/claude-symbol.png | [Claude AI symbol](https://commons.wikimedia.org/wiki/File:Claude_AI_symbol.svg), Wikimedia Commons | CC0 for the file; Claude is a trademark of Anthropic | Rendered as a 500 × 500 PNG |
| slides/source/figure/openai-blossom.png | [OpenAI brand assets](https://openai.com/brand/) | OpenAI brand guidelines; OpenAI is a trademark of OpenAI | None |

The two logos only credit the tools used to prepare the benchmarks and the slides.
