"""
Funções utilitárias para a camada Gold — construção das dimensões e
da tabela fato do modelo estrela para análise de preços de livros.

Este módulo contém apenas funções — a execução acontece no notebook
`notebooks/04_aggregate_gold.ipynb`.
"""

from typing import List

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

CATALOG = "lakehouse_catalog"


def build_dim_tempo(df: DataFrame, date_column: str = "dt_coleta") -> DataFrame:
    """Constrói a dimensão tempo a partir das datas de coleta distintas."""
    return (
        df.select(date_column)
        .distinct()
        .withColumnRenamed(date_column, "data")
        .withColumn("ano", F.year("data"))
        .withColumn("mes", F.month("data"))
        .withColumn("trimestre", F.quarter("data"))
        .withColumn("nome_mes", F.date_format("data", "MMMM"))
    )


def build_dim_livro(df: DataFrame) -> DataFrame:
    """Constrói a dimensão livro (um registro por id_livro)."""
    return df.select("id_livro", "titulo", "categoria").dropDuplicates(["id_livro"])


def build_dim_categoria(df: DataFrame) -> DataFrame:
    """Constrói a dimensão categoria."""
    return df.select("categoria").distinct()


def build_fato_preco_livro(
    silver_df: DataFrame,
    dim_livro: DataFrame,
    dim_categoria: DataFrame,
    dim_tempo: DataFrame,
) -> DataFrame:
    """Troca os valores da Silver pelas chaves das dimensões e monta a fato.

    As dimensões devem ser lidas das tabelas Gold, já com as chaves `sk_*`.
    """
    return (
        silver_df.join(dim_livro.select("id_livro", "sk_livro"), "id_livro")
        .join(dim_categoria.select("categoria", "sk_categoria"), "categoria")
        .join(
            dim_tempo.select(F.col("data").alias("dt_coleta"), "sk_tempo"),
            "dt_coleta",
        )
        .select(
            "sk_livro", "sk_categoria", "sk_tempo", "preco", "rating", "disponivel"
        )
    )


def merge_gold_table(df: DataFrame, table_name: str, key_cols: List[str]) -> None:
    """Atualiza a tabela Gold por MERGE: altera o que existe e insere o que é novo.

    A coluna de identidade não entra no INSERT, então o Delta gera a chave
    dos registros novos e mantém a dos antigos entre execuções.
    """
    view = f"novos_{table_name}"
    df.createOrReplaceTempView(view)

    condicao = " AND ".join(f"t.{c} = s.{c}" for c in key_cols)
    outras = [c for c in df.columns if c not in key_cols]
    colunas = ", ".join(df.columns)
    valores = ", ".join(f"s.{c}" for c in df.columns)
    update = (
        "WHEN MATCHED THEN UPDATE SET " + ", ".join(f"t.{c} = s.{c}" for c in outras)
        if outras
        else ""
    )

    df.sparkSession.sql(
        f"""
        MERGE INTO {CATALOG}.gold.{table_name} AS t
        USING {view} AS s
        ON {condicao}
        {update}
        WHEN NOT MATCHED THEN INSERT ({colunas}) VALUES ({valores})
        """
    )
