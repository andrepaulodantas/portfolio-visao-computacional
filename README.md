# Detecta

Local object-detection demo for the portfolio of **André Paulo Dantas de Araújo**.
Demonstração local de detecção de objetos para o portfólio de **André Paulo Dantas de Araújo**.

The interface takes a photograph, draws the boxes and lists class, score and inference time.
A interface recebe uma fotografia, desenha as caixas e lista classe, escore e tempo de inferência.

![Detection on the Taichung sample: people and cars with boxes, a score table, the confidence threshold and the inference time. / Detecção na amostra de Taichung: pessoas e carros com caixas, tabela de escores, limiar de confiança e tempo de inferência.](docs/screenshot.png)

*Taichung sidewalk sample (玄史生, CC0), threshold 0.35, YOLO26n on CPU. Photographs and licenses are listed with the samples. / Amostra de calçada em Taichung (玄史生, CC0), limiar 0,35, modelo YOLO26n em CPU. As fotografias e as licenças estão na seção de amostras.*

## Architecture / Arquitetura

```mermaid
flowchart LR
  subgraph browser [Next.js]
    UI[Upload or sample / Upload ou amostra]
    Painel[Table, threshold and time / Tabela, limiar e tempo]
  end
  subgraph api [FastAPI]
    Detect["POST /detect"]
    Modo{DETECTOR}
    Yolo[Ultralytics YOLO]
    Contorno[OpenCV contours / OpenCV contornos]
    Anota[Boxes and annotated JPEG / Caixas e JPEG anotado]
  end
  UI -->|image and confidence / imagem e confiança| Detect
  Detect --> Modo
  Modo -->|yolo or auto / yolo ou auto| Yolo
  Modo -->|fallback| Contorno
  Yolo --> Anota
  Contorno --> Anota
  Anota --> Painel
```

The browser posts the image to `POST /detect`. With `DETECTOR=auto` (the default) the API loads YOLO on the first call and stores the weights in `backend/.cache/weights/`, which Git ignores. If the weights or Ultralytics are missing, or if `DETECTOR=fallback`, the OpenCV contour detector runs instead. Tests and GitHub Actions use only that path and do not download a checkpoint.

O navegador envia a imagem ao `POST /detect`. Com `DETECTOR=auto` (padrão) a API carrega o YOLO na primeira chamada e guarda os pesos em `backend/.cache/weights/`, diretório ignorado pelo Git. Se os pesos ou a Ultralytics não estiverem disponíveis, ou se `DETECTOR=fallback`, entra o detector de contornos do OpenCV. Os testes e o GitHub Actions usam só esse caminho e não baixam checkpoint.

---

# English

## What this is

Detecta is an object-detection workbench. It isolates the camera step that shows up in right-of-way inspection: an image goes in, a detector returns boxes, classes and scores, and a UI shows the annotated frame and the latency. Railway safety work with cameras, LiDAR and YOLO is the reason for that cut. This repository does not read point clouds and it is not an operational system. The default model is YOLO26n, the Ultralytics nano, trained on COCO and comfortable on CPU.

## Stack

| Layer | Choice |
| --- | --- |
| API | Python 3.11+, FastAPI, Uvicorn |
| Detection | Ultralytics YOLO (`yolo26n.pt` by default) |
| Fallback | OpenCV contours, no weight download |
| UI | Next.js, React, TypeScript, Tailwind CSS |
| Tests | pytest with `DETECTOR=fallback`; `tsc --noEmit` on the frontend |
| Delivery | `scripts/dev.sh`, optional Docker Compose, GitHub Actions |

## Layout

```
.
├── backend/
│   ├── app/                 # FastAPI, YOLO, fallback and annotation
│   ├── tests/               # pytest, no weight download
│   ├── requirements.txt     # API, OpenCV and pytest
│   ├── requirements-ml.txt  # Ultralytics
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── app/                 # Next.js UI
│   ├── public/samples/      # photographs and the synthetic figure
│   └── Dockerfile
├── scripts/
│   ├── dev.sh               # starts the API and the UI
│   └── prepare_samples.py   # rebuilds the samples from their sources
├── docs/screenshot.png
├── docker-compose.yml
└── .github/workflows/ci.yml
```

The virtual environment lives at `backend/.venv` and is not committed. Checkpoints (`*.pt`) and `backend/.cache/` stay out of Git as well.

## Prerequisites

- Git
- Python 3.11 or 3.12. This repository was exercised with CPython 3.12.3.
- Node.js 20 or newer and npm 10. It was exercised with Node.js 22.23.5 and npm 10.9.9.
- An NVIDIA GPU is optional. The default device is the CPU. To use a GPU, install a CUDA build of PyTorch that matches the driver and export `YOLO_DEVICE=cuda` (or `0`). The nano checkpoint is the one meant to run without a GPU.

## Run it locally

From the repository root:

```bash
git clone https://github.com/andrepaulodantas/portfolio-visao-computacional.git
cd portfolio-visao-computacional

python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r backend/requirements.txt -r backend/requirements-ml.txt

npm ci --prefix frontend
```

The CPU build of PyTorch is installed first on purpose. Installing `requirements-ml.txt` alone can pull a much larger CUDA build.

Start both processes:

```bash
./scripts/dev.sh
```

- UI: http://127.0.0.1:3000
- API and schema: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

The first detection with `DETECTOR=auto` downloads `yolo26n.pt` (about 5 MB) into `backend/.cache/weights/`. Later calls reuse the file. Upload an image, pick a sample or move the confidence threshold. The table, the annotated frame and the latency come from `POST /detect`.

To stay on the fallback, with no Ultralytics and no download:

```bash
DETECTOR=fallback ./scripts/dev.sh
```

In that mode every box is class `object` / `objeto`.

### Variables

| Variable | Default | Role |
| --- | --- | --- |
| `DETECTOR` | `auto` | `auto`, `yolo` or `fallback` |
| `YOLO_MODEL` | `yolo26n.pt` | Ultralytics checkpoint name |
| `YOLO_DEVICE` | `cpu` | `cpu`, `cuda` or the GPU index |
| `YOLO_ALLOW_DOWNLOAD` | `1` | `0` refuses to download missing weights |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | URL the browser calls |
| `CORS_ORIGINS` | localhost and 127.0.0.1 on port 3000 | origins the API accepts |

`.env.example` lists the same keys. `dev.sh` reads variables you have already exported; it does not load that file by itself.

## Tests

With the venv active, and without downloading weights:

```bash
cd backend
DETECTOR=fallback YOLO_ALLOW_DOWNLOAD=0 pytest -q
cd ..
npm run typecheck --prefix frontend
```

Pytest covers API health, fallback boxes and scores, the confidence filter, a blank image, an invalid file, and the guarantee that this path does not import Ultralytics. `.github/workflows/ci.yml` runs both commands.

## Switch models

1. Stop `dev.sh` (Ctrl+C).
2. Export the checkpoint you want. Names Ultralytics can download:
   - `yolo26n.pt`, the default nano, lightest on CPU
   - `yolo26s.pt`, small, a bit more accurate and slower on CPU
   - `yolo11n.pt` or `yolov8n.pt`, nano checkpoints from earlier generations
3. Start again. The first request writes the new file under `backend/.cache/weights/`.

```bash
YOLO_MODEL=yolo26s.pt YOLO_DEVICE=cpu ./scripts/dev.sh
```

`DETECTOR=yolo` makes the API return 503 when the model fails to load, instead of falling back. `YOLO_ALLOW_DOWNLOAD=0` blocks the download when the file is not in the cache yet. The process keeps the model in memory, so changing `YOLO_MODEL` means a restart.

On a machine with a CUDA build of PyTorch:

```bash
YOLO_DEVICE=cuda YOLO_MODEL=yolo26n.pt ./scripts/dev.sh
```

## Docker Compose

Optional. The API image includes PyTorch and is large. The first detection stores weights in the `yolo-weights` volume.

```bash
docker compose up --build
```

The UI published at http://127.0.0.1:3000 calls the API at http://127.0.0.1:8000.

## API

`POST /detect` takes `multipart/form-data` with `file` (PNG, JPEG or WebP, up to 8 MB) and `confidence` (0.01 to 0.99; the API default is 0.25 and the UI default is 0.35). The response includes `engine`, `model`, `device`, `inference_ms`, the size of the image that was used, `detections` (`class_id`, `class_name`, `label_pt`, `score`, `box` as xyxy) and `annotated_image` as a JPEG data URL. The long side is capped at 1600 px before inference; boxes match that frame.

```bash
curl -s \
  -F "file=@frontend/public/samples/taichung.jpg" \
  -F "confidence=0.35" \
  http://127.0.0.1:8000/detect \
  | python -c "import json,sys; d=json.load(sys.stdin); d.pop('annotated_image'); print(json.dumps(d, ensure_ascii=False, indent=2))"
```

## Samples and licenses

The code is MIT. The photographs are not: each one keeps its source license. They were resized so the long side is 1280 px; the original is at the link.

| File | Author | License | Source |
| --- | --- | --- | --- |
| `frontend/public/samples/gotanda.jpg` | nesnad | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Jr_gotanda_station_platform_and_train_june_2014.jpg |
| `frontend/public/samples/taichung.jpg` | 玄史生 | CC0 1.0 | https://commons.wikimedia.org/wiki/File:Visitors_on_Sidewalk_Walking_to_Greater_Taichung_International_Expo_Center_20150801.jpg |
| `frontend/public/samples/retriever.jpg` | Barras | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:A_Golden_Retriever-9_(Barras).JPG |
| `frontend/public/samples/bus.jpg` | Marc Ryckaert | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:El_Gouna_Bus_R01.jpg |
| `frontend/public/samples/sintetico.png` | André Paulo Dantas de Araújo | MIT | Drawn with OpenCV for this repository (`scripts/prepare_samples.py`) |

`scripts/prepare_samples.py` refuses a Commons photo whose short license is not CC0, CC BY 2.0, 2.5, 3.0 or 4.0, or public domain.

## Code license

MIT. Copyright (c) 2026 André Paulo Dantas de Araújo. See `LICENSE`.

---

# Português

## O que é

A Detecta é uma bancada de detecção de objetos. Ela isola o passo de câmera que aparece em inspeção de via: uma imagem entra, um modelo de detecção devolve caixas, classes e escores, e uma interface mostra o quadro anotado e o tempo. O trabalho de segurança ferroviária com câmera, LiDAR e YOLO motiva o recorte. Este repositório não lê nuvem de pontos nem substitui um sistema de operação. O modelo padrão é o YOLO26n, o tamanho nano da Ultralytics, treinado no COCO e adequado a CPU.

## Stack

| Camada | Escolha |
| --- | --- |
| API | Python 3.11+, FastAPI, Uvicorn |
| Detecção | Ultralytics YOLO (`yolo26n.pt` por padrão) |
| Fallback | OpenCV, contornos, sem download de pesos |
| Interface | Next.js, React, TypeScript, Tailwind CSS |
| Testes | pytest com `DETECTOR=fallback`; `tsc --noEmit` no frontend |
| Entrega | `scripts/dev.sh`, Docker Compose opcional, GitHub Actions |

## Estrutura

```
.
├── backend/
│   ├── app/                 # FastAPI, YOLO, fallback e anotação
│   ├── tests/               # pytest, sem baixar pesos
│   ├── requirements.txt     # API, OpenCV e pytest
│   ├── requirements-ml.txt  # Ultralytics
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── app/                 # interface Next.js
│   ├── public/samples/      # fotografias e figura sintética
│   └── Dockerfile
├── scripts/
│   ├── dev.sh               # sobe API e interface
│   └── prepare_samples.py   # recria as amostras a partir das fontes
├── docs/screenshot.png
├── docker-compose.yml
└── .github/workflows/ci.yml
```

O ambiente virtual fica em `backend/.venv` e não é commitado. Os checkpoints (`*.pt`) e `backend/.cache/` também ficam de fora.

## Pré-requisitos

- Git
- Python 3.11 ou 3.12. Este repositório foi exercitado com CPython 3.12.3.
- Node.js 20 ou superior e npm 10. Foi exercitado com Node.js 22.23.5 e npm 10.9.9.
- GPU NVIDIA, opcional. O padrão é CPU. Para usar a placa, instale um PyTorch com CUDA compatível com o driver e exporte `YOLO_DEVICE=cuda` (ou `0`). O checkpoint nano foi escolhido para rodar sem GPU.

## Executar localmente

Na raiz do repositório:

```bash
git clone https://github.com/andrepaulodantas/portfolio-visao-computacional.git
cd portfolio-visao-computacional

python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r backend/requirements.txt -r backend/requirements-ml.txt

npm ci --prefix frontend
```

O PyTorch de CPU vem primeiro de propósito. Instalar só o `requirements-ml.txt` pode puxar uma build CUDA bem maior.

Suba os dois processos:

```bash
./scripts/dev.sh
```

- Interface: http://127.0.0.1:3000
- API e esquema: http://127.0.0.1:8000/docs
- Saúde: http://127.0.0.1:8000/health

A primeira detecção com `DETECTOR=auto` baixa `yolo26n.pt` (cerca de 5 MB) para `backend/.cache/weights/`. As chamadas seguintes reutilizam o arquivo. Envie uma imagem, escolha uma amostra ou mova o limiar de confiança. A tabela, o quadro anotado e o tempo vêm do `POST /detect`.

Para ficar só no fallback, sem Ultralytics e sem download:

```bash
DETECTOR=fallback ./scripts/dev.sh
```

Nesse modo a classe das caixas é `object` / `objeto`.

### Variáveis

| Variável | Padrão | Função |
| --- | --- | --- |
| `DETECTOR` | `auto` | `auto`, `yolo` ou `fallback` |
| `YOLO_MODEL` | `yolo26n.pt` | nome do checkpoint Ultralytics |
| `YOLO_DEVICE` | `cpu` | `cpu`, `cuda` ou o índice da GPU |
| `YOLO_ALLOW_DOWNLOAD` | `1` | `0` recusa baixar pesos ausentes |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | URL que o navegador usa |
| `CORS_ORIGINS` | localhost e 127.0.0.1 na porta 3000 | origens aceitas pela API |

Há um modelo dessas chaves em `.env.example`. O `dev.sh` lê o ambiente já exportado; ele não carrega o arquivo sozinho.

## Testes

Com o venv ativo e sem baixar pesos:

```bash
cd backend
DETECTOR=fallback YOLO_ALLOW_DOWNLOAD=0 pytest -q
cd ..
npm run typecheck --prefix frontend
```

O pytest cobre saúde da API, caixas e escores no fallback, filtro por confiança, imagem vazia, arquivo inválido e a garantia de que esse caminho não importa a Ultralytics. O workflow em `.github/workflows/ci.yml` repete os dois comandos.

## Trocar o modelo

1. Interrompa o `dev.sh` (Ctrl+C).
2. Exporte o checkpoint desejado. Exemplos que a Ultralytics baixa pelo nome:
   - `yolo26n.pt`, padrão, nano, o mais leve em CPU
   - `yolo26s.pt`, small, um pouco mais preciso e mais lento em CPU
   - `yolo11n.pt` ou `yolov8n.pt`, nanos das gerações anteriores
3. Suba de novo. A primeira requisição grava o arquivo novo em `backend/.cache/weights/`.

```bash
YOLO_MODEL=yolo26s.pt YOLO_DEVICE=cpu ./scripts/dev.sh
```

`DETECTOR=yolo` faz a API responder 503 se o modelo não carregar, em vez de cair no fallback. `YOLO_ALLOW_DOWNLOAD=0` impede o download quando o arquivo ainda não está no cache. O processo guarda o modelo em memória: mudar `YOLO_MODEL` pede reinício.

GPU, quando houver uma build CUDA do PyTorch:

```bash
YOLO_DEVICE=cuda YOLO_MODEL=yolo26n.pt ./scripts/dev.sh
```

## Docker Compose

Opcional. A imagem da API inclui o PyTorch e fica grande. Na primeira detecção os pesos vão para o volume `yolo-weights`.

```bash
docker compose up --build
```

A interface publicada em http://127.0.0.1:3000 chama a API em http://127.0.0.1:8000.

## API

`POST /detect` recebe `multipart/form-data` com `file` (PNG, JPEG ou WebP, até 8 MB) e `confidence` (0,01 a 0,99; o padrão da API é 0,25 e o da interface é 0,35). A resposta traz `engine`, `model`, `device`, `inference_ms`, o tamanho da imagem usada, `detections` (`class_id`, `class_name`, `label_pt`, `score`, `box` em xyxy) e `annotated_image` em data URL JPEG. O lado maior é limitado a 1600 px antes da inferência; as caixas estão nesse quadro.

```bash
curl -s \
  -F "file=@frontend/public/samples/taichung.jpg" \
  -F "confidence=0.35" \
  http://127.0.0.1:8000/detect \
  | python -c "import json,sys; d=json.load(sys.stdin); d.pop('annotated_image'); print(json.dumps(d, ensure_ascii=False, indent=2))"
```

## Amostras e licenças

O código está sob a licença MIT. As fotografias não: cada uma permanece na licença de origem. Foram redimensionadas para o lado maior de 1280 px; o original está no link.

| Arquivo | Autor | Licença | Fonte |
| --- | --- | --- | --- |
| `frontend/public/samples/gotanda.jpg` | nesnad | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Jr_gotanda_station_platform_and_train_june_2014.jpg |
| `frontend/public/samples/taichung.jpg` | 玄史生 | CC0 1.0 | https://commons.wikimedia.org/wiki/File:Visitors_on_Sidewalk_Walking_to_Greater_Taichung_International_Expo_Center_20150801.jpg |
| `frontend/public/samples/retriever.jpg` | Barras | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:A_Golden_Retriever-9_(Barras).JPG |
| `frontend/public/samples/bus.jpg` | Marc Ryckaert | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:El_Gouna_Bus_R01.jpg |
| `frontend/public/samples/sintetico.png` | André Paulo Dantas de Araújo | MIT | Desenhada com OpenCV para este repositório (`scripts/prepare_samples.py`) |

`scripts/prepare_samples.py` recusa uma foto do Commons cuja licença curta não seja CC0, CC BY 2.0, 2.5, 3.0 ou 4.0, ou domínio público.

## Licença do código

MIT. Copyright (c) 2026 André Paulo Dantas de Araújo. Veja `LICENSE`.
