# syntax=docker/dockerfile:1
FROM pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime@sha256:db80a41f8428644cebcb3d75b0b62df334ab6c0e75785951eb25f48bfbd42407 AS native-preview

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    XDG_CACHE_HOME=/data/cache \
    HF_HOME=/data/cache/huggingface \
    TORCH_HOME=/data/cache/torch \
    TORCHINDUCTOR_CACHE_DIR=/data/cache/torchinductor \
    CUDA_CACHE_PATH=/data/cache/nvidia \
    TRITON_CACHE_DIR=/data/cache/triton

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 python3-venv \
    && rm -rf /var/lib/apt/lists/*

ADD --checksum=sha256:7f2453e65242c7cab3bdecaa16dff5dda89754a7b408a4480d6e1382c8fcc6fc https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/59789a7f786c4dcee4926556472810861aee3c90 /tmp/comfyui.tar.gz
RUN mkdir /opt/comfyui \
    && tar -xzf /tmp/comfyui.tar.gz --strip-components=1 -C /opt/comfyui \
    && python -m venv --system-site-packages /opt/comfyui-venv \
    && /opt/comfyui-venv/bin/python -m pip install --no-cache-dir 'torch==2.13.0' -r /opt/comfyui/requirements.txt \
    && rm /tmp/comfyui.tar.gz

ENV PATH="/opt/comfyui-venv/bin:${PATH}"

WORKDIR /opt/comfyui
USER 1000:1000
ENTRYPOINT ["/opt/comfyui-venv/bin/python", "/opt/comfyui/main.py"]
CMD ["--base-directory", "/data", "--listen", "0.0.0.0", "--port", "8188", "--cuda-device", "0", "--reserve-vram", "1.0", "--offline", "--disable-all-custom-nodes"]

FROM native-preview AS ultratex

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libegl1 libegl-mesa0 libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

ADD --checksum=sha256:6b1fbb81abfaa6099fff19a1d0bbfff688c6ee29a62065ff3b294c163e7b7bb5 https://codeload.github.com/Mstafa-awad/UltraTex-ComfyUI-nodes/tar.gz/4dea3ff0c61e0ec0aa82808ffe2299f14089db92 /tmp/ultratex.tar.gz
ADD --checksum=sha256:1b581293d3aeff3de2dcd9de794711f1b6ee953b12a12e066a5daac5d51aa4be https://codeload.github.com/city96/ComfyUI-GGUF/tar.gz/4dfc025e4be06ba9c210bd1189546f7af67f445d /tmp/gguf.tar.gz

COPY enable-egl.py /tmp/enable-egl.py
RUN mkdir -p /opt/ultratex-nodes/comfyui_ultratex_modular /opt/ultratex-nodes/ComfyUI-GGUF \
    && tar -xzf /tmp/ultratex.tar.gz --strip-components=1 -C /opt/ultratex-nodes/comfyui_ultratex_modular \
    && tar -xzf /tmp/gguf.tar.gz --strip-components=1 -C /opt/ultratex-nodes/ComfyUI-GGUF \
    && /opt/comfyui-venv/bin/python /tmp/enable-egl.py /opt/ultratex-nodes/comfyui_ultratex_modular/core/render.py \
    && /opt/comfyui-venv/bin/python -m pip install --no-cache-dir \
       'gguf==0.17.1' 'moderngl==5.12.0' 'glcontext==3.0.0' 'trimesh==4.9.0' 'threadpoolctl==3.6.0' \
    && /opt/comfyui-venv/bin/python -c 'import gguf, moderngl, triton, trimesh, threadpoolctl, psutil' \
    && rm /tmp/ultratex.tar.gz /tmp/gguf.tar.gz /tmp/enable-egl.py

COPY extra_model_paths.yaml /opt/ultratex-extra-model-paths.yaml
USER 1000:1000

FROM ultratex AS vecshape

USER root
ADD --checksum=sha256:f346f716e702c0cd431e46195782b5a7a7f153aea1fd8eff30abf1efe83d5cea https://codeload.github.com/Mstafa-awad/VecShape-ComfyUI-nodes/tar.gz/3afe2c5b9dfb72bb77a5b35ee727d23457c8b9a8 /tmp/vecshape.tar.gz
RUN mkdir -p /opt/ultratex-nodes/VecShape-ComfyUI-nodes \
    && tar -xzf /tmp/vecshape.tar.gz --strip-components=1 -C /opt/ultratex-nodes/VecShape-ComfyUI-nodes \
    && /opt/comfyui-venv/bin/python -m pip install --no-cache-dir 'scikit-image==0.25.2' \
    && /opt/comfyui-venv/bin/python -c 'import skimage, torch, torchvision, transformers, huggingface_hub' \
    && rm /tmp/vecshape.tar.gz

USER 1000:1000
