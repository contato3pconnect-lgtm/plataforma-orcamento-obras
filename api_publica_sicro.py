"""
Módulo: api_publica_sicro.py
Documento de Referência: API-001/2026 e DAS-001/2026
Conformidade: Padrões de Interoperabilidade e-PING (OpenAPI 3.0), LAI e Manual DNIT
Descrição: API REST pública de livre acesso para cálculo auditável de Composições
           de Preços Unitários (SICRO) com rastreabilidade de fonte primária.
"""

from decimal import Decimal
from typing import List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from motor_calculo_sicro import (
    ComposicaoSicro,
    ItemEquipamento,
    ItemMaoDeObra,
    ItemMaterialOuSubcomposicao,
    ItemTransporteDMT,
    MetadadosFontePrimaria,
)

app = FastAPI(
    title="API Pública de Orçamentação de Obras (SICRO / SINAPI)",
    description=(
        "Serviço interoperável (padrão e-PING / OpenAPI 3.0) para cálculo auditável de "
        "Composições de Preços Unitários conforme o Manual de Custos de Infraestrutura "
        "de Transportes do DNIT, Decreto nº 7.983/2013 e Lei nº 14.133/2021."
    ),
    version="1.0.0",
    contact={
        "name": "Governança Técnica — Plataforma Aberta de Engenharia de Custos",
    },
)

# Permite que a futura interface web (Frontend) se comunique com esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# MODELOS DE ENTRADA AUDITÁVEIS (CONTRATO DE DADOS JSON / e-PING)
# ============================================================================


class FontePrimariaSchema(BaseModel):
    orgao_emissor: str = Field(
        default="DNIT - Departamento Nacional de Infraestrutura de Transportes",
        description="Órgão oficial responsável pela publicação da tabela.",
    )
    sigla_base: str = Field(default="SICRO", description="Sigla da base referencial.")
    uf: str = Field(default="DF", min_length=2, max_length=2, description="Unidade da Federação.")
    competencia: str = Field(default="2022-04", description="Mês/Ano de referência (AAAA-MM).")
    regime_tributario: str = Field(
        default="DESONERADO", description="Regime de encargos: ONERADO ou DESONERADO."
    )
    arquivo_oficial: str = Field(
        default="SICRO_DF_2022_04_Desonerado.7z",
        description="Nome exato do pacote oficial publicado pelo órgão.",
    )
    hash_sha256: str = Field(
        default="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        description="Assinatura criptográfica SHA-256 do arquivo oficial.",
    )


class EquipamentoSchema(BaseModel):
    codigo: str = Field(..., examples=["E9762"])
    descricao: str = Field(..., examples=["Vibroacabadora de asfalto sobre esteiras"])
    quantidade: Decimal = Field(..., examples=["1.0000"])
    utilizacao_operativa: Decimal = Field(..., examples=["0.7100"])
    utilizacao_improdutiva: Decimal = Field(..., examples=["0.2900"])
    custo_horario_produtivo: Decimal = Field(..., examples=["242.7600"])
    custo_horario_improdutivo: Decimal = Field(..., examples=["48.9200"])


class MaoDeObraSchema(BaseModel):
    codigo: str = Field(..., examples=["P9824"])
    descricao: str = Field(..., examples=["Servente"])
    quantidade: Decimal = Field(..., examples=["4.0000"])
    salario_horario: Decimal = Field(..., examples=["17.9700"])


class ItemAuxiliarSchema(BaseModel):
    codigo: str = Field(..., examples=["6416078"])
    descricao: str = Field(..., examples=["Usinagem de concreto betuminoso a quente - faixa C"])
    unidade: str = Field(..., examples=["t"])
    coeficiente: Decimal = Field(..., examples=["1.0200"])
    custo_unitario_referencia: Decimal = Field(..., examples=["315.4000"])


class TransporteDmtSchema(BaseModel):
    codigo_servico: str = Field(..., examples=["5914373"])
    descricao: str = Field(..., examples=["Transporte com caminhão basculante de 10 m³"])
    fator_consumo: Decimal = Field(..., examples=["1.0200"])
    dmt_ln_km: Decimal = Field(default=Decimal("0"), examples=["0.0100"])
    tarifa_ln: Decimal = Field(default=Decimal("0"), examples=["1.8500"])
    dmt_rp_km: Decimal = Field(default=Decimal("0"), examples=["0.0000"])
    tarifa_rp: Decimal = Field(default=Decimal("0"), examples=["1.4200"])
    dmt_pv_km: Decimal = Field(default=Decimal("0"), examples=["9.2930"])
    tarifa_pv: Decimal = Field(default=Decimal("0"), examples=["0.9800"])


class RequisicaoCalculoCpuSicro(BaseModel):
    codigo_oficial: str = Field(default="4011353")
    descricao: str = Field(
        default="Concreto betuminoso usinado a quente - faixa C"
    )
    unidade: str = Field(default="t")
    producao_equipe: Decimal = Field(default=Decimal("70.0000"))
    fic: Decimal = Field(default=Decimal("1.0400"), description="Fator de Influência de Chuvas")
    fit: Decimal = Field(default=Decimal("1.0000"), description="Fator de Interferência de Tráfego")
    fonte: FontePrimariaSchema = Field(default_factory=FontePrimariaSchema)
    grupo_a_equipamentos: List[EquipamentoSchema] = Field(default_factory=list)
    grupo_b_mao_de_obra: List[MaoDeObraSchema] = Field(default_factory=list)
    grupo_c_materiais: List[ItemAuxiliarSchema] = Field(default_factory=list)
    grupo_d_atividades_auxiliares: List[ItemAuxiliarSchema] = Field(default_factory=list)
    grupo_e_tempo_fixo: List[ItemAuxiliarSchema] = Field(default_factory=list)
    grupo_f_transportes: List[TransporteDmtSchema] = Field(default_factory=list)


# ============================================================================
# ENDPOINTS PÚBLICOS (ACESSO LIVRE E AUDITÁVEL)
# ============================================================================


@app.get("/", tags=["Governança e Status"])
def verificar_integridade_servico():
    """
    Endpoint de verificação de disponibilidade e conformidade normativa do serviço.
    """
    return {
        "servico": "API Pública de Orçamentação de Obras (SICRO & SINAPI)",
        "status": "OPERACIONAL",
        "versao_motor": "1.0.0-HOMOLOGADO",
        "conformidade": [
            "Decreto nº 7.983/2013",
            "Lei nº 14.133/2021",
            "Manual de Custos de Infraestrutura de Transportes (DNIT)",
            "Padrões de Interoperabilidade e-PING (OpenAPI 3.0)",
        ],
        "documentacao_interativa": "/docs",
    }


@app.post("/api/v1/sicro/calcular-cpu", tags=["Motor de Cálculo SICRO"])
def calcular_composicao_sicro(dados: RequisicaoCalculoCpuSicro):
    """
    Calcula uma Composição de Preço Unitário (CPU) completa do SICRO com aritmética
    decimal exata, ponderação operativa/improdutiva, FIC/FIT, atividades auxiliares,
    tempo fixo e transporte por DMT (LN, RP, PV).
    """
    try:
        fonte = MetadadosFontePrimaria(
            orgao_emissor=dados.fonte.orgao_emissor,
            sigla_base=dados.fonte.sigla_base,
            uf=dados.fonte.uf.upper(),
            competencia=dados.fonte.competencia,
            regime_tributario=dados.fonte.regime_tributario.upper(),
            arquivo_oficial=dados.fonte.arquivo_oficial,
            hash_sha256=dados.fonte.hash_sha256,
        )

        cpu = ComposicaoSicro(
            codigo_oficial=dados.codigo_oficial,
            descricao=dados.descricao,
            unidade=dados.unidade,
            producao_equipe=dados.producao_equipe,
            fic=dados.fic,
            fit=dados.fit,
            fonte=fonte,
            grupo_a_equipamentos=[
                ItemEquipamento(**eq.model_dump()) for eq in dados.grupo_a_equipamentos
            ],
            grupo_b_mao_de_obra=[
                ItemMaoDeObra(**mo.model_dump()) for mo in dados.grupo_b_mao_de_obra
            ],
            grupo_c_materiais=[
                ItemMaterialOuSubcomposicao(**mat.model_dump()) for mat in dados.grupo_c_materiais
            ],
            grupo_d_atividades_auxiliares=[
                ItemMaterialOuSubcomposicao(**aux.model_dump())
                for aux in dados.grupo_d_atividades_auxiliares
            ],
            grupo_e_tempo_fixo=[
                ItemMaterialOuSubcomposicao(**tf.model_dump()) for tf in dados.grupo_e_tempo_fixo
            ],
            grupo_f_transportes=[
                ItemTransporteDMT(**tr.model_dump()) for tr in dados.grupo_f_transportes
            ],
        )

        return cpu.calcular_cpu_completa()

    except ValueError as erro_validacao:
        raise HTTPException(status_code=422, detail=str(erro_validacao))