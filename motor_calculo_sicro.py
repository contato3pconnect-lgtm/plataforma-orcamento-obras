"""
Módulo: motor_calculo_sicro.py
Documento de Referência: COD-001/2026 e MCM-001/2026
Conformidade: Decreto nº 7.983/2013, Lei nº 14.133/2021 e Manual de Custos DNIT
Descrição: Motor de cálculo decimal auditável para Composições de Preços Unitários (SICRO).
"""

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import List, Optional

# Configura precisão interna de 28 dígitos significativos (ADR-001 / RNF-001)
getcontext().prec = 28


def arredondar_oficial(valor: Decimal, casas: int = 4) -> Decimal:
    """
    Aplica o arredondamento padrão ABNT NBR 5891 (Round Half Up).
    Por padrão: 4 casas decimais para custos intermediários/analíticos
    e 2 casas decimais para fechamento de planilha orçamentária.
    """
    formato = "0." + ("0" * casas)
    return valor.quantize(Decimal(formato), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class MetadadosFontePrimaria:
    """
    Garante a linhagem documental (Data Lineage) exigida para auditoria pública.
    """
    orgao_emissor: str          # Ex: "DNIT - Coordenação-Geral de Custos (CGCIT)"
    sigla_base: str             # Ex: "SICRO"
    uf: str                     # Ex: "DF"
    competencia: str            # Ex: "2022-04" (Abril/2022)
    regime_tributario: str      # "ONERADO" ou "DESONERADO"
    arquivo_oficial: str        # Ex: "SICRO_DF_2022_04_Desonerado.7z"
    hash_sha256: str            # Hash criptográfico do arquivo oficial ingerido
    versao_motor: str = "1.0.0-HOMOLOGADO"


@dataclass
class ItemEquipamento:
    """Grupo A: Equipamentos com ponderação Operativa e Improdutiva (RN-005)."""
    codigo: str
    descricao: str
    quantidade: Decimal
    utilizacao_operativa: Decimal
    utilizacao_improdutiva: Decimal
    custo_horario_produtivo: Decimal
    custo_horario_improdutivo: Decimal

    def calcular(self) -> dict:
        # Valida se a soma operativa + improdutiva fecha 1.00 (100% da hora)
        soma_util = self.utilizacao_operativa + self.utilizacao_improdutiva
        if soma_util != Decimal("1.00"):
            raise ValueError(
                f"Equipamento {self.codigo}: soma operativa + improdutiva ({soma_util}) difere de 1.00."
            )

        custo_horario_ponderado = arredondar_oficial(
            (self.utilizacao_operativa * self.custo_horario_produtivo)
            + (self.utilizacao_improdutiva * self.custo_horario_improdutivo),
            casas=4,
        )
        custo_horario_total = arredondar_oficial(
            self.quantidade * custo_horario_ponderado,
            casas=4,
        )
        return {
            "codigo": self.codigo,
            "descricao": self.descricao,
            "quantidade": str(self.quantidade),
            "utilizacao_operativa": str(self.utilizacao_operativa),
            "utilizacao_improdutiva": str(self.utilizacao_improdutiva),
            "custo_horario_ponderado": str(custo_horario_ponderado),
            "custo_horario_total": str(custo_horario_total),
            "_valor_decimal": custo_horario_total,
        }


@dataclass
class ItemMaoDeObra:
    """Grupo B: Mão de Obra direta da equipe."""
    codigo: str
    descricao: str
    quantidade: Decimal
    salario_horario: Decimal

    def calcular(self) -> dict:
        custo_total = arredondar_oficial(self.quantidade * self.salario_horario, casas=4)
        return {
            "codigo": self.codigo,
            "descricao": self.descricao,
            "quantidade": str(self.quantidade),
            "salario_horario": str(self.salario_horario),
            "custo_horario_total": str(custo_total),
            "_valor_decimal": custo_total,
        }


@dataclass
class ItemMaterialOuSubcomposicao:
    """Usado para Grupo C (Materiais), Grupo D (Ativ. Auxiliares) e Grupo E (Tempo Fixo)."""
    codigo: str
    descricao: str
    unidade: str
    coeficiente: Decimal
    custo_unitario_referencia: Decimal

    def calcular(self) -> dict:
        custo_total = arredondar_oficial(
            self.coeficiente * self.custo_unitario_referencia,
            casas=4,
        )
        return {
            "codigo": self.codigo,
            "descricao": self.descricao,
            "unidade": self.unidade,
            "coeficiente": str(self.coeficiente),
            "custo_unitario": str(self.custo_unitario_referencia),
            "custo_total": str(custo_total),
            "_valor_decimal": custo_total,
        }


@dataclass
class ItemTransporteDMT:
    """Grupo F: Transporte com Distância Média de Transporte em LN, RP e PV (RN-008)."""
    codigo_servico: str
    descricao: str
    fator_consumo: Decimal              # Ex: 1.02 t/t (inclui perda/empolamento)
    dmt_ln_km: Decimal = Decimal("0")   # Leito Natural (km)
    tarifa_ln: Decimal = Decimal("0")   # Tarifa R$/t.km em LN
    dmt_rp_km: Decimal = Decimal("0")   # Revestimento Primário (km)
    tarifa_rp: Decimal = Decimal("0")   # Tarifa R$/t.km em RP
    dmt_pv_km: Decimal = Decimal("0")   # Pavimentado (km)
    tarifa_pv: Decimal = Decimal("0")   # Tarifa R$/t.km em PV

    def calcular(self) -> dict:
        custo_por_tonelada = (
            (self.dmt_ln_km * self.tarifa_ln)
            + (self.dmt_rp_km * self.tarifa_rp)
            + (self.dmt_pv_km * self.tarifa_pv)
        )
        custo_total = arredondar_oficial(self.fator_consumo * custo_por_tonelada, casas=4)
        return {
            "codigo": self.codigo_servico,
            "descricao": self.descricao,
            "fator_consumo": str(self.fator_consumo),
            "dmt_ln_km": str(self.dmt_ln_km),
            "dmt_rp_km": str(self.dmt_rp_km),
            "dmt_pv_km": str(self.dmt_pv_km),
            "custo_total": str(custo_total),
            "_valor_decimal": custo_total,
        }


@dataclass
class ComposicaoSicro:
    """Estrutura completa de uma CPU SICRO (Grupos A a F + FIC/FIT)."""
    codigo_oficial: str
    descricao: str
    unidade: str
    producao_equipe: Decimal
    fonte: MetadadosFontePrimaria
    fic: Decimal = Decimal("1.0000")
    fit: Decimal = Decimal("1.0000")
    grupo_a_equipamentos: List[ItemEquipamento] = field(default_factory=list)
    grupo_b_mao_de_obra: List[ItemMaoDeObra] = field(default_factory=list)
    grupo_c_materiais: List[ItemMaterialOuSubcomposicao] = field(default_factory=list)
    grupo_d_atividades_auxiliares: List[ItemMaterialOuSubcomposicao] = field(default_factory=list)
    grupo_e_tempo_fixo: List[ItemMaterialOuSubcomposicao] = field(default_factory=list)
    grupo_f_transportes: List[ItemTransporteDMT] = field(default_factory=list)

    def calcular_cpu_completa(self) -> dict:
        if self.producao_equipe <= Decimal("0"):
            raise ValueError("A produção da equipe deve ser estritamente maior que zero.")

        # 1. Grupo A - Equipamentos
        res_a = [eq.calcular() for eq in self.grupo_a_equipamentos]
        total_grupo_a = sum((item["_valor_decimal"] for item in res_a), Decimal("0"))

        # 2. Grupo B - Mão de Obra
        res_b = [mo.calcular() for mo in self.grupo_b_mao_de_obra]
        total_grupo_b = sum((item["_valor_decimal"] for item in res_b), Decimal("0"))

        # 3. Custo Horário da Equipe e Execução com FIC/FIT (RN-006)
        custo_horario_equipe = arredondar_oficial(total_grupo_a + total_grupo_b, casas=4)
        custo_execucao_base = arredondar_oficial(
            custo_horario_equipe / self.producao_equipe, casas=4
        )
        custo_execucao_corrigido = arredondar_oficial(
            custo_execucao_base * self.fic * self.fit, casas=4
        )

        # 4. Grupo C - Materiais
        res_c = [mat.calcular() for mat in self.grupo_c_materiais]
        total_grupo_c = sum((item["_valor_decimal"] for item in res_c), Decimal("0"))

        # 5. Grupo D - Atividades Auxiliares
        res_d = [aux.calcular() for aux in self.grupo_d_atividades_auxiliares]
        total_grupo_d = sum((item["_valor_decimal"] for item in res_d), Decimal("0"))

        # 6. Grupo E - Tempo Fixo
        res_e = [tf.calcular() for tf in self.grupo_e_tempo_fixo]
        total_grupo_e = sum((item["_valor_decimal"] for item in res_e), Decimal("0"))

        # 7. Grupo F - Transportes (DMT)
        res_f = [tr.calcular() for tr in self.grupo_f_transportes]
        total_grupo_f = sum((item["_valor_decimal"] for item in res_f), Decimal("0"))

        # 8. Fechamento Analítico (4 casas) e Planilha Sintética (2 casas)
        custo_unitario_analitico = arredondar_oficial(
            custo_execucao_corrigido
            + total_grupo_c
            + total_grupo_d
            + total_grupo_e
            + total_grupo_f,
            casas=4,
        )
        custo_unitario_planilha = arredondar_oficial(custo_unitario_analitico, casas=2)

        return {
            "cabecalho": {
                "codigo": self.codigo_oficial,
                "descricao": self.descricao,
                "unidade": self.unidade,
                "producao_equipe": str(self.producao_equipe),
                "fic": str(self.fic),
                "fit": str(self.fit),
            },
            "resumo_grupos": {
                "grupo_a_horario": str(total_grupo_a),
                "grupo_b_horario": str(total_grupo_b),
                "custo_horario_equipe": str(custo_horario_equipe),
                "custo_execucao_base": str(custo_execucao_base),
                "custo_execucao_com_fic_fit": str(custo_execucao_corrigido),
                "grupo_c_materiais": str(total_grupo_c),
                "grupo_d_atividades_auxiliares": str(total_grupo_d),
                "grupo_e_tempo_fixo": str(total_grupo_e),
                "grupo_f_transportes": str(total_grupo_f),
            },
            "fechamento": {
                "custo_unitario_analitico_4_casas": str(custo_unitario_analitico),
                "custo_unitario_direto_2_casas": str(custo_unitario_planilha),
            },
            "selo_auditoria_fonte_primaria": {
                "orgao_emissor": self.fonte.orgao_emissor,
                "base": self.fonte.sigla_base,
                "uf": self.fonte.uf,
                "competencia": self.fonte.competencia,
                "regime_tributario": self.fonte.regime_tributario,
                "arquivo_oficial": self.fonte.arquivo_oficial,
                "hash_sha256": self.fonte.hash_sha256,
                "versao_motor": self.fonte.versao_motor,
            },
        }