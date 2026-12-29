"""Coleta os livros fora do Databricks e grava dados/livros.json.

Use quando o workspace não tiver acesso ao site. Depois, envie o arquivo para
/Volumes/lakehouse_catalog/bronze/landing_volume/livros/
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from common.scraping_utils import CATEGORIAS, save_raw_to_volume, scrape_categoria

livros = []
for categoria, url in CATEGORIAS.items():
    coletados = scrape_categoria(url, categoria, max_paginas=2)
    livros.extend(coletados)
    print(f"{categoria}: {len(coletados)} livros")

destino = RAIZ / "dados"
destino.mkdir(exist_ok=True)
print(f"{len(livros)} livros em {save_raw_to_volume(livros, str(destino))}")
