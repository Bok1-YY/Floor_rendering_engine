# Depth Anything V2 Small ONNX

- Runtime name: `depth-anything-v2-small-onnx-v1`
- File: `depth_anything_v2_small.onnx`
- SHA-256: `afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c`
- Architecture/weights: Depth Anything V2 Small, 24.8M parameters
- Upstream project: https://github.com/DepthAnything/Depth-Anything-V2
- ONNX distribution: https://huggingface.co/onnx-community/depth-anything-v2-small
- License: Apache License 2.0 (Small model and distribution metadata)
- Input: normalized RGB NCHW, dynamic height/width; Floor Engine uses 518x518
- Output: relative predicted depth; it is not interpreted as metric room depth

Floor Engine uses the model only as local boundary/occlusion evidence. Camera
height, plank dimensions and manufacturer-film dimensions remain explicit
physical inputs and are never inferred from this relative-depth tensor.
