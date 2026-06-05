import os
import csv
from pathlib import Path

import qrcode
import streamlit as st
from PIL import Image, ImageDraw, ImageFont


# ======================================================
# CONFIGURAÇÕES GERAIS
# ======================================================

PASTA_PADRAO_SAIDA = "qrcodes_app_saida"
ARQUIVO_CONTROLE = "controle_qrcodes.csv"
TAMANHO_LOTE = 10000


# ======================================================
# FUNÇÕES AUXILIARES
# ======================================================

def formatar_codigo(numero: int, digitos: int) -> str:
    """
    Transforma o número em texto com zeros à esquerda.
    Exemplo:
    numero=1, digitos=5 -> 00001
    """
    return f"{numero:0{digitos}d}"


def carregar_fonte(tamanho_fonte: int):
    """
    Tenta carregar Arial no Windows.
    Se não encontrar, usa a fonte padrão do Pillow.
    """
    fontes_possiveis = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
    ]

    for caminho_fonte in fontes_possiveis:
        if os.path.exists(caminho_fonte):
            return ImageFont.truetype(caminho_fonte, tamanho_fonte)

    return ImageFont.load_default()


def gerar_qrcode_base(conteudo: str, box_size: int, border: int) -> Image.Image:
    """
    Gera a imagem base do QR Code.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )

    qr.add_data(conteudo)
    qr.make(fit=True)

    imagem = qr.make_image(fill_color="black", back_color="white")
    return imagem.convert("RGB")


def adicionar_texto_embaixo(
    imagem_qr: Image.Image,
    texto: str,
    tamanho_fonte: int,
    espaco_acima_texto: int,
    margem_inferior: int,
) -> Image.Image:
    """
    Cria uma imagem nova com espaço embaixo e escreve o texto centralizado.
    """
    fonte = carregar_fonte(tamanho_fonte)

    largura_qr, altura_qr = imagem_qr.size

    imagem_temporaria = Image.new("RGB", (largura_qr, altura_qr), "white")
    desenho_temporario = ImageDraw.Draw(imagem_temporaria)

    caixa_texto = desenho_temporario.textbbox((0, 0), texto, font=fonte)
    largura_texto = caixa_texto[2] - caixa_texto[0]
    altura_texto = caixa_texto[3] - caixa_texto[1]

    nova_altura = altura_qr + espaco_acima_texto + altura_texto + margem_inferior

    imagem_final = Image.new("RGB", (largura_qr, nova_altura), "white")
    imagem_final.paste(imagem_qr, (0, 0))

    desenho_final = ImageDraw.Draw(imagem_final)

    posicao_x = (largura_qr - largura_texto) // 2
    posicao_y = altura_qr + espaco_acima_texto

    desenho_final.text((posicao_x, posicao_y), texto, fill="black", font=fonte)

    return imagem_final


def gerar_qrcode_final(
    conteudo_qrcode: str,
    escrever_texto_embaixo: bool,
    texto_embaixo: str,
    box_size: int,
    border: int,
    tamanho_fonte: int,
    espaco_acima_texto: int,
    margem_inferior: int,
) -> Image.Image:
    """
    Gera o QR Code final, com ou sem texto embaixo.
    """
    imagem_qr = gerar_qrcode_base(conteudo_qrcode, box_size, border)

    if not escrever_texto_embaixo:
        return imagem_qr

    return adicionar_texto_embaixo(
        imagem_qr=imagem_qr,
        texto=texto_embaixo,
        tamanho_fonte=tamanho_fonte,
        espaco_acima_texto=espaco_acima_texto,
        margem_inferior=margem_inferior,
    )


def criar_pasta_lote(pasta_saida: Path, numero: int, numero_final: int) -> Path:
    """
    Cria subpastas por lote para não colocar arquivos demais em uma única pasta.
    """
    lote_inicio = ((numero - 1) // TAMANHO_LOTE) * TAMANHO_LOTE + 1
    lote_fim = min(lote_inicio + TAMANHO_LOTE - 1, numero_final)

    nome_pasta_lote = f"lote_{lote_inicio:05d}_a_{lote_fim:05d}"
    caminho_pasta_lote = pasta_saida / nome_pasta_lote
    caminho_pasta_lote.mkdir(parents=True, exist_ok=True)

    return caminho_pasta_lote


# ======================================================
# INTERFACE DO SISTEMA
# ======================================================

st.set_page_config(
    page_title="Gerador de QR Codes Sequenciais",
    page_icon="🔳",
    layout="centered",
)

st.title("Gerador de QR Codes Sequenciais")

st.write(
    "Informe o número inicial e final para gerar QR Codes em sequência. "
    "Você também pode escolher se deseja escrever um texto embaixo da imagem."
)

st.divider()

coluna_1, coluna_2 = st.columns(2)

with coluna_1:
    numero_inicial = st.number_input(
        "Número inicial",
        min_value=1,
        value=1,
        step=1,
    )

with coluna_2:
    numero_final = st.number_input(
        "Número final",
        min_value=1,
        value=10,
        step=1,
    )

digitos = st.number_input(
    "Quantidade de dígitos",
    min_value=1,
    max_value=20,
    value=5,
    step=1,
    help="Exemplo: com 5 dígitos, o número 1 vira 00001.",
)

pasta_saida_digitada = st.text_input(
    "Nome da pasta de saída",
    value=PASTA_PADRAO_SAIDA,
)

st.divider()

st.subheader("Configuração da imagem")

box_size = st.slider(
    "Tamanho do QR Code",
    min_value=5,
    max_value=30,
    value=10,
    step=1,
)

border = st.slider(
    "Margem branca do QR Code",
    min_value=1,
    max_value=10,
    value=4,
    step=1,
)

escrever_texto_embaixo = st.checkbox(
    "Escrever texto embaixo da imagem",
    value=False,
)

texto_modelo = ""

if escrever_texto_embaixo:
    texto_modelo = st.text_input(
        "Texto embaixo",
        value="{codigo}",
        help=(
            "Use {codigo} para colocar o código formatado. "
            "Exemplo: QR {codigo} vira QR 00001."
        ),
    )

    tamanho_fonte = st.slider(
        "Tamanho da fonte",
        min_value=8,
        max_value=80,
        value=24,
        step=1,
    )

    espaco_acima_texto = st.slider(
        "Espaço entre o QR Code e o texto",
        min_value=0,
        max_value=100,
        value=10,
        step=1,
    )

    margem_inferior = st.slider(
        "Margem inferior abaixo do texto",
        min_value=0,
        max_value=100,
        value=20,
        step=1,
    )
else:
    tamanho_fonte = 24
    espaco_acima_texto = 10
    margem_inferior = 20

st.divider()

quantidade = int(numero_final) - int(numero_inicial) + 1

st.write(f"Quantidade de QR Codes a gerar: **{quantidade}**")

if quantidade <= 0:
    st.error("O número final precisa ser maior ou igual ao número inicial.")

if quantidade > 100000:
    st.warning(
        "Você está tentando gerar mais de 100.000 QR Codes. "
        "Isso pode demorar bastante e ocupar muito espaço em disco."
    )

botao_gerar = st.button("Gerar QR Codes", type="primary")


# ======================================================
# EXECUÇÃO DA GERAÇÃO
# ======================================================

if botao_gerar and quantidade > 0:
    pasta_saida = Path(pasta_saida_digitada)
    pasta_saida.mkdir(parents=True, exist_ok=True)

    caminho_csv = pasta_saida / ARQUIVO_CONTROLE

    barra_progresso = st.progress(0)
    status = st.empty()

    try:
        with open(caminho_csv, mode="w", newline="", encoding="utf-8") as arquivo_csv:
            escritor = csv.writer(arquivo_csv, delimiter=";")
            escritor.writerow(["numero", "conteudo_qrcode", "texto_embaixo", "arquivo"])

            total = quantidade

            for indice, numero in enumerate(range(int(numero_inicial), int(numero_final) + 1), start=1):
                conteudo_qrcode = formatar_codigo(numero, int(digitos))

                if escrever_texto_embaixo:
                    texto_embaixo = texto_modelo.replace("{codigo}", conteudo_qrcode)
                    texto_embaixo = texto_embaixo.replace("{numero}", str(numero))
                else:
                    texto_embaixo = ""

                caminho_pasta_lote = criar_pasta_lote(
                    pasta_saida=pasta_saida,
                    numero=numero,
                    numero_final=int(numero_final),
                )

                nome_arquivo = f"{conteudo_qrcode}.png"
                caminho_arquivo = caminho_pasta_lote / nome_arquivo

                imagem_final = gerar_qrcode_final(
                    conteudo_qrcode=conteudo_qrcode,
                    escrever_texto_embaixo=escrever_texto_embaixo,
                    texto_embaixo=texto_embaixo,
                    box_size=box_size,
                    border=border,
                    tamanho_fonte=tamanho_fonte,
                    espaco_acima_texto=espaco_acima_texto,
                    margem_inferior=margem_inferior,
                )

                imagem_final.save(caminho_arquivo)

                escritor.writerow([
                    numero,
                    conteudo_qrcode,
                    texto_embaixo,
                    str(caminho_arquivo),
                ])

                progresso = indice / total
                barra_progresso.progress(progresso)

                if indice % 100 == 0 or indice == total:
                    status.write(f"Gerando... {indice} de {total}")

        st.success("QR Codes gerados com sucesso!")
        st.write(f"Pasta de saída: `{pasta_saida.resolve()}`")
        st.write(f"Arquivo de controle: `{caminho_csv.resolve()}`")

    except Exception as erro:
        st.error("Ocorreu um erro durante a geração.")
        st.exception(erro)