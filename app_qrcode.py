import io
import csv
import zipfile
from datetime import datetime

import qrcode
import streamlit as st
from PIL import Image, ImageDraw, ImageFont


# ======================================================
# CONFIGURAÇÕES GERAIS
# ======================================================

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
    Tenta carregar uma fonte comum.
    Se não encontrar, usa a fonte padrão do Pillow.
    """
    fontes_possiveis = [
        "arial.ttf",
        "calibri.ttf",
        "DejaVuSans.ttf",
    ]

    for fonte in fontes_possiveis:
        try:
            return ImageFont.truetype(fonte, tamanho_fonte)
        except Exception:
            pass

    return ImageFont.load_default()


def gerar_qrcode_base(conteudo: str, box_size: int, border: int) -> Image.Image:
    """
    Gera a imagem base do QR Code.
    O conteúdo gravado dentro do QR Code será exatamente o texto recebido.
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


def montar_nome_lote(numero_inicial: int, numero_final: int, indice: int) -> str:
    """
    Monta o nome da pasta de lote dentro do ZIP.
    O lote é calculado considerando o intervalo escolhido pelo usuário.
    """
    lote_indice = (indice - 1) // TAMANHO_LOTE
    lote_inicio = numero_inicial + (lote_indice * TAMANHO_LOTE)
    lote_fim = min(lote_inicio + TAMANHO_LOTE - 1, numero_final)

    return f"lote_{lote_inicio:05d}_a_{lote_fim:05d}"


def normalizar_nome_zip(nome_zip: str) -> str:
    """
    Garante que o arquivo final termine com .zip.
    """
    nome_zip = nome_zip.strip()

    if not nome_zip:
        nome_zip = "qrcodes.zip"

    if not nome_zip.lower().endswith(".zip"):
        nome_zip += ".zip"

    return nome_zip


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
    "Ao final, o sistema disponibiliza um arquivo ZIP para download."
)

st.warning(
    "Para grandes volumes, teste primeiro com poucos QR Codes. "
    "Gerar milhares de imagens pode demorar e consumir memória do navegador/servidor."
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

nome_zip = st.text_input(
    "Nome do arquivo ZIP",
    value="qrcodes.zip",
    help="Exemplo: qrcodes_cliente_x.zip",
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

if escrever_texto_embaixo:
    texto_modelo = st.text_input(
        "Texto embaixo",
        value="{codigo}",
        help=(
            "Use {codigo} para colocar o código formatado. "
            "Exemplo: Patrimônio {codigo} vira Patrimônio 00001."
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
    texto_modelo = ""
    tamanho_fonte = 24
    espaco_acima_texto = 10
    margem_inferior = 20

st.divider()

quantidade = int(numero_final) - int(numero_inicial) + 1

if quantidade > 0:
    primeiro_codigo = formatar_codigo(int(numero_inicial), int(digitos))
    ultimo_codigo = formatar_codigo(int(numero_final), int(digitos))

    st.write(f"Quantidade de QR Codes a gerar: **{quantidade}**")
    st.write(f"Primeiro código: `{primeiro_codigo}`")
    st.write(f"Último código: `{ultimo_codigo}`")
else:
    st.error("O número final precisa ser maior ou igual ao número inicial.")

if quantidade > 20000:
    st.warning(
        "Você está tentando gerar mais de 20.000 QR Codes. "
        "Pode funcionar, mas o arquivo ZIP pode ficar grande e o processo pode demorar."
    )

if quantidade > 100000:
    st.error(
        "Por segurança, este app está limitado a 100.000 QR Codes por geração. "
        "Reduza o intervalo."
    )

botao_gerar = st.button("Gerar arquivo ZIP", type="primary")


# ======================================================
# GERAÇÃO DO ZIP
# ======================================================

if botao_gerar:
    if quantidade <= 0:
        st.stop()

    if quantidade > 100000:
        st.stop()

    nome_zip_final = normalizar_nome_zip(nome_zip)

    barra_progresso = st.progress(0)
    status = st.empty()

    zip_buffer = io.BytesIO()
    csv_buffer = io.StringIO(newline="")

    escritor_csv = csv.writer(csv_buffer, delimiter=";")
    escritor_csv.writerow([
        "numero",
        "conteudo_qrcode",
        "texto_embaixo",
        "arquivo_no_zip",
    ])

    try:
        with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as arquivo_zip:
            total = quantidade

            for indice, numero in enumerate(
                range(int(numero_inicial), int(numero_final) + 1),
                start=1,
            ):
                conteudo_qrcode = formatar_codigo(int(numero), int(digitos))

                if escrever_texto_embaixo:
                    texto_embaixo = texto_modelo.replace("{codigo}", conteudo_qrcode)
                    texto_embaixo = texto_embaixo.replace("{numero}", str(numero))
                else:
                    texto_embaixo = ""

                imagem_final = gerar_qrcode_final(
                    conteudo_qrcode=conteudo_qrcode,
                    escrever_texto_embaixo=escrever_texto_embaixo,
                    texto_embaixo=texto_embaixo,
                    box_size=int(box_size),
                    border=int(border),
                    tamanho_fonte=int(tamanho_fonte),
                    espaco_acima_texto=int(espaco_acima_texto),
                    margem_inferior=int(margem_inferior),
                )

                imagem_buffer = io.BytesIO()
                imagem_final.save(imagem_buffer, format="PNG")

                nome_lote = montar_nome_lote(
                    numero_inicial=int(numero_inicial),
                    numero_final=int(numero_final),
                    indice=int(indice),
                )

                nome_arquivo_png = f"{conteudo_qrcode}.png"
                caminho_no_zip = f"{nome_lote}/{nome_arquivo_png}"

                arquivo_zip.writestr(caminho_no_zip, imagem_buffer.getvalue())

                escritor_csv.writerow([
                    numero,
                    conteudo_qrcode,
                    texto_embaixo,
                    caminho_no_zip,
                ])

                if indice % 50 == 0 or indice == total:
                    progresso = indice / total
                    barra_progresso.progress(progresso)
                    status.write(f"Gerando... {indice} de {total}")

            arquivo_zip.writestr(
                "controle_qrcodes.csv",
                csv_buffer.getvalue().encode("utf-8-sig"),
            )

        zip_buffer.seek(0)

        st.session_state["zip_bytes"] = zip_buffer.getvalue()
        st.session_state["zip_file_name"] = nome_zip_final
        st.session_state["zip_created_at"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        barra_progresso.progress(1.0)
        status.write("ZIP gerado com sucesso.")

        st.success("Arquivo ZIP gerado com sucesso!")

    except Exception as erro:
        st.error("Ocorreu um erro durante a geração do ZIP.")
        st.exception(erro)


# ======================================================
# BOTÃO DE DOWNLOAD
# ======================================================

if "zip_bytes" in st.session_state:
    st.divider()

    st.subheader("Download")

    st.write(f"Arquivo gerado em: **{st.session_state['zip_created_at']}**")
    st.write(f"Nome do arquivo: `{st.session_state['zip_file_name']}`")

    st.download_button(
        label="Baixar QR Codes em ZIP",
        data=st.session_state["zip_bytes"],
        file_name=st.session_state["zip_file_name"],
        mime="application/zip",
        type="primary",
    )

    st.info(
        "Se você alterar qualquer configuração acima, clique novamente em "
        "'Gerar arquivo ZIP' antes de baixar."
    )
