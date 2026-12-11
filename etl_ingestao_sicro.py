"""
Módulo: etl_ingestao_sicro.py
Documento de Referência: ETL-001/2026 e MDD-001/2026
Conformidade: Decreto nº 7.983/2013, Lei nº 14.133/2021 e Diretrizes de Auditoria TCU/CGU
Descrição: Pipeline ETL para leitura, validação de esquema, cálculo de hash SHA-256
           e preparação de lotes oficiais do SICRO/DNIT para carga imutável.
"""

import csv
import hashlib
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import List, Dict, Any


@dataclass(frozen=True)
class RegistroAuditoriaLote:
    """Registo de linhagem documental (Data Lineage) para a tabela referencial.lotes_ingestao."""
    orgao_emissor: str
    sigla_base: str
    uf: str
    competencia: str
    regime_tributario: str
    nome_arquivo_oficial: str
    hash_sha256: str
    total_registros_validos: int
    total_registros_sem_cotacao: int
    status_homologacao: str
    ingerido_em_utc: str


def calcular_sha256_arquivo(caminho_arquivo: Path) -> str:
    """
    Calcula a assinatura criptográfica SHA-256 do ficheiro oficial original.
    Garante que qualquer auditor (DNIT/TCU) possa comprovar que a tabela não foi adulterada.
    """
    sha256 = hashlib.sha256()
    with open(caminho_arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            sha256.update(bloco)
    return sha256.hexdigest()


def converter_decimal_br(valor_texto: str) -> Decimal:
    """
    Converte números no formato tabular brasileiro (ex: '1.242,7600') para Decimal exacto.
    """
    limpo = valor_texto.strip().replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo)
    except InvalidOperation as exc:
        raise ValueError(f"Valor numérico inválido encontrado na fonte oficial: '{valor_texto}'") from exc


class PipelineIngestaoSicro:
    """
    Processa planilhas tabulares oficiais do SICRO (Equipamentos, Mão de Obra e Materiais)
    em modo de validação estrita (Staging -> Homologação).
    """

    COLUNAS_OBRIGATORIAS_EQUIPAMENTOS = {
        "CODIGO",
        "DESCRICAO",
        "CUSTO_HORARIO_PRODUTIVO",
        "CUSTO_HORARIO_IMPRODUTIVO",
    }

    def __init__(self, uf: str, competencia: str, regime_tributario: str):
        if regime_tributario not in ("ONERADO", "DESONERADO"):
            raise ValueError("Regime tributário deve ser 'ONERADO' ou 'DESONERADO'.")
        self.uf = uf.upper()
        self.competencia = competencia
        self.regime_tributario = regime_tributario

    def processar_tabela_equipamentos(self, caminho_csv: Path) -> Dict[str, Any]:
        if not caminho_csv.exists():
            raise FileNotFoundError(f"Ficheiro oficial não encontrado: {caminho_csv}")

        hash_oficial = calcular_sha256_arquivo(caminho_csv)
        itens_normalizados: List[Dict[str, Any]] = []
        sem_cotacao = 0

        with open(caminho_csv, mode="r", encoding="utf-8-sig") as f:
            leitor = csv.DictReader(f, delimiter=";")
            if leitor.fieldnames is None:
                raise ValueError("Ficheiro CSV vazio ou sem cabeçalho.")

            colunas_presentes = {c.strip().upper() for c in leitor.fieldnames}
            faltantes = self.COLUNAS_OBRIGATORIAS_EQUIPAMENTOS - colunas_presentes
            if faltantes:
                raise ValueError(
                    f"Alteração de layout detectada na fonte oficial. Colunas ausentes: {faltantes}"
                )

            for numero_linha, linha in enumerate(leitor, start=2):
                codigo = linha["CODIGO"].strip()
                descricao = linha["DESCRICAO"].strip()
                prod_raw = linha["CUSTO_HORARIO_PRODUTIVO"].strip()
                imp_raw = linha["CUSTO_HORARIO_IMPRODUTIVO"].strip()

                # Trata a Regra de Negócio RN-003 (Insumos sem cotação oficial na UF)
                if not prod_raw or prod_raw in ("-", "N/D", "0,0000"):
                    sem_cotacao += 1
                    itens_normalizados.append({
                        "codigo_oficial": codigo,
                        "descricao": descricao,
                        "custo_horario_produtivo": None,
                        "custo_horario_improdutivo": None,
                        "sem_cotacao_uf": True,
                    })
                    continue

                custo_prod = converter_decimal_br(prod_raw)
                custo_imp = converter_decimal_br(imp_raw)

                itens_normalizados.append({
                    "codigo_oficial": codigo,
                    "descricao": descricao,
                    "custo_horario_produtivo": str(custo_prod),
                    "custo_horario_improdutivo": str(custo_imp),
                    "sem_cotacao_uf": False,
                })

        auditoria = RegistroAuditoriaLote(
            orgao_emissor="DNIT - Departamento Nacional de Infraestrutura de Transportes",
            sigla_base="SICRO",
            uf=self.uf,
            competencia=self.competencia,
            regime_tributario=self.regime_tributario,
            nome_arquivo_oficial=caminho_csv.name,
            hash_sha256=hash_oficial,
            total_registros_validos=len(itens_normalizados),
            total_registros_sem_cotacao=sem_cotacao,
            status_homologacao="VALIDADO_PARA_CARGA_POSTGRESQL",
            ingerido_em_utc=datetime.now(timezone.utc).isoformat(),
        )

        return {
            "auditoria_lote": asdict(auditoria),
            "amostra_dados_normalizados": itens_normalizados,
        }


def executar_teste_etl():
    """Cria um ficheiro de amostra oficial DNIT e executa o pipeline de validação."""
    pasta_atual = Path(__file__).parent
    arquivo_amostra = pasta_atual / "amostra_sicro_df_2022_04_equipamentos.csv"

    conteudo_oficial_simulado = (
        "CODIGO;DESCRICAO;CUSTO_HORARIO_PRODUTIVO;CUSTO_HORARIO_IMPRODUTIVO\n"
        "E9762;Vibroacabadora de asfalto sobre esteiras;242,7600;48,9200\n"
        "E9514;Rolo compactador vibratório tandem;168,4500;36,1000\n"
        "E9901;Equipamento especial sem cotação na UF;-;-\n"
    )
    arquivo_amostra.write_text(conteudo_oficial_simulado, encoding="utf-8")

    pipeline = PipelineIngestaoSicro(
        uf="DF",
        competencia="2022-04",
        regime_tributario="DESONERADO",
    )
    resultado = pipeline.processar_tabela_equipamentos(arquivo_amostra)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    executar_teste_etl()