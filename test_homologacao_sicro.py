import json
from decimal import Decimal
from motor_calculo_sicro import (
    ComposicaoSicro,
    ItemEquipamento,
    ItemMaoDeObra,
    ItemMaterialOuSubcomposicao,
    ItemTransporteDMT,
    MetadadosFontePrimaria,
)


def executar_demonstracao_homologacao():
    fonte_df_abr_2022 = MetadadosFontePrimaria(
        orgao_emissor="DNIT - Departamento Nacional de Infraestrutura de Transportes",
        sigla_base="SICRO",
        uf="DF",
        competencia="2022-04",
        regime_tributario="DESONERADO",
        arquivo_oficial="SICRO_DF_2022_04_Desonerado.7z",
        hash_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    )

    cpu_cbuq = ComposicaoSicro(
        codigo_oficial="4011353",
        descricao="Concreto betuminoso usinado a quente - faixa C (Exemplo Homologação)",
        unidade="t",
        producao_equipe=Decimal("70.0000"),
        fic=Decimal("1.0400"),
        fit=Decimal("1.0000"),
        fonte=fonte_df_abr_2022,
        grupo_a_equipamentos=[
            ItemEquipamento(
                codigo="E9762",
                descricao="Vibroacabadora de asfalto sobre esteiras",
                quantidade=Decimal("1.0000"),
                utilizacao_operativa=Decimal("0.7100"),
                utilizacao_improdutiva=Decimal("0.2900"),
                custo_horario_produtivo=Decimal("242.7600"),
                custo_horario_improdutivo=Decimal("48.9200"),
            )
        ],
        grupo_b_mao_de_obra=[
            ItemMaoDeObra(
                codigo="P9824",
                descricao="Servente",
                quantidade=Decimal("4.0000"),
                salario_horario=Decimal("17.9700"),
            )
        ],
        grupo_d_atividades_auxiliares=[
            ItemMaterialOuSubcomposicao(
                codigo="6416078",
                descricao="Usinagem de concreto betuminoso a quente - faixa C",
                unidade="t",
                coeficiente=Decimal("1.0200"),
                custo_unitario_referencia=Decimal("315.4000"),
            )
        ],
        grupo_e_tempo_fixo=[
            ItemMaterialOuSubcomposicao(
                codigo="6416143",
                descricao="Carga, manobra e descarga de mistura betuminosa",
                unidade="t",
                coeficiente=Decimal("1.0200"),
                custo_unitario_referencia=Decimal("4.8500"),
            )
        ],
        grupo_f_transportes=[
            ItemTransporteDMT(
                codigo_servico="5914373",
                descricao="Transporte com caminhão basculante de 10 m³",
                fator_consumo=Decimal("1.0200"),
                dmt_ln_km=Decimal("0.0100"),
                tarifa_ln=Decimal("1.8500"),
                dmt_rp_km=Decimal("0.0000"),
                tarifa_rp=Decimal("1.4200"),
                dmt_pv_km=Decimal("9.2930"),
                tarifa_pv=Decimal("0.9800"),
            )
        ],
    )

    resultado = cpu_cbuq.calcular_cpu_completa()
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    executar_demonstracao_homologacao()