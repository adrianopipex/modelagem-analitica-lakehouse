"""Testes do scraping, sem internet: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import scraping_utils as su

CARD = """<article class="product_pod"><h3><a href="../../../a-book_1/index.html"
title="A Book">A B...</a></h3><p class="star-rating Three"></p>
<p class="price_color">£51.77</p><p class="availability"> In stock </p></article>"""
URL = su.BASE_URL + "catalogue/category/books/travel_2/index.html"


def pagina(extra=""):
    return BeautifulSoup(CARD + extra, "html.parser")


class TestScraping(unittest.TestCase):
    def test_campos_e_link_do_livro(self):
        livro = su.parse_book_card(pagina().article, "Travel", URL)
        self.assertEqual(livro["url_produto"], su.BASE_URL + "catalogue/a-book_1/index.html")
        self.assertEqual(livro["preco_raw"], "£51.77")
        self.assertEqual(livro["rating_raw"], "Three")
        self.assertEqual(livro["disponibilidade_raw"], "In stock")

    def test_segue_a_paginacao_e_respeita_o_limite(self):
        com_proxima = pagina('<li class="next"><a href="page-2.html">next</a></li>')
        with patch.object(su, "fetch_page", return_value=com_proxima) as busca:
            livros = su.scrape_categoria(URL, "Travel", max_paginas=2)
        self.assertEqual(len(livros), 2)
        self.assertEqual(busca.call_args.args[0], URL.replace("index", "page-2"))


if __name__ == "__main__":
    unittest.main()
