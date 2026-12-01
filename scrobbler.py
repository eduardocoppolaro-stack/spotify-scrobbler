import csv
import os
import requests

CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["SPOTIFY_REFRESH_TOKEN"]
ARQUIVO_CSV = "historico_spotify.csv"
COLUNAS = ["played_at", "musica", "artista", "album", "duracao_ms", "capa_url"]

# 1. Pede um Access Token novo usando o Refresh Token
token_res = requests.post(
    "https://accounts.spotify.com/api/token",
    data={"grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN},
    auth=(CLIENT_ID, CLIENT_SECRET),
)
token_res.raise_for_status()
access_token = token_res.json()["access_token"]

# 2. Busca as últimas 50 músicas tocadas
headers = {"Authorization": f"Bearer {access_token}"}
res = requests.get(
    "https://api.spotify.com/v1/me/player/recently-played?limit=50",
    headers=headers,
)
res.raise_for_status()
itens = res.json().get("items", [])

# 3. Lê o histórico atual e atualiza o cabeçalho se ainda não tiver a coluna capa_url
ja_salvos = set()
linhas_existentes = []
arquivo_existe = os.path.isfile(ARQUIVO_CSV)
precisa_migrar = False

if arquivo_existe:
    with open(ARQUIVO_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames and "capa_url" not in reader.fieldnames:
            precisa_migrar = True
        for row in reader:
            ja_salvos.add(row["played_at"])
            if precisa_migrar:
                linhas_existentes.append([
                    row.get("played_at", ""),
                    row.get("musica", ""),
                    row.get("artista", ""),
                    row.get("album", ""),
                    row.get("duracao_ms", ""),
                    "",
                ])

if precisa_migrar:
    with open(ARQUIVO_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUNAS)
        writer.writerows(linhas_existentes)

# 4. Salva apenas as músicas novas (com a URL da capa)
novas = 0
with open(ARQUIVO_CSV, mode="a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    if not arquivo_existe:
        writer.writerow(COLUNAS)

    for item in reversed(itens):
        played_at = item["played_at"]
        if played_at not in ja_salvos:
            track = item["track"]
            artistas = ", ".join(a["name"] for a in track["artists"])
            imagens = track["album"].get("images", [])
            capa_url = imagens[1]["url"] if len(imagens) > 1 else (imagens[0]["url"] if imagens else "")
            writer.writerow([
                played_at,
                track["name"],
                artistas,
                track["album"]["name"],
                track["duration_ms"],
                capa_url,
            ])
            novas += 1

print(f"Concluído! {novas} músicas novas salvas.")
