# CLIPSeg rd64 refined — quantized ONNX

- Runtime name: `clipseg-rd64-refined-quantized-floor-v1`
- Model file: `clipseg_rd64_quantized.onnx`
- Model SHA-256: `049010b152839f339d6115e668d560860d0031f7b750b24828c07167ba68812a`
- Tokenizer SHA-256: `342739d4a4b111d4b1bda83a96f5c518e1b162cc597252ac89ded17681791d31`
- Base model: https://huggingface.co/CIDAS/clipseg-rd64-refined
- ONNX distribution: https://huggingface.co/Xenova/clipseg-rd64-refined
- Model-card license declaration: Apache-2.0
- Paper: Image Segmentation Using Text and Image Prompts, CVPR 2022

Floor Engine runs `floor` and `flooring` locally and takes their maximum
probability. CLIPSeg supplies semantic class evidence only; MobileSAM
refines boundaries and Depth Anything V2 audits occlusion discontinuities.
