# Guia de publicação: GitHub Pages e Zenodo

## 1. Rever antes de publicar

1. Confirmar com a instituição que os modelos C1-C4, U1 e U2 podem ser redistribuídos.
2. Confirmar que U1 e U2 não contêm identificadores pessoais ou metadados sensíveis.
3. Colocar os STEP originais em `public/downloads/cad/<FANTOMA>/`.
4. Atualizar `public/downloads/cad/cad_manifest.csv` com os nomes dos STEP.
5. Escolher a licença dos dados e substituir o texto provisório de `DATA_LICENSE.md`.
6. Preencher o título do artigo, autores, ORCID e afiliações em `CITATION.cff`.

## 2. Gerar e validar o pacote

Abrir PowerShell nesta pasta e executar:

```powershell
python scripts/export_dataset.py
npm install
npm run build
npm run preview
```

Abrir o endereço apresentado pelo `npm run preview` e verificar:

- C1-C4 contêm 4-EM, 7-EM e FBG;
- U1-U2 contêm 7-EM e FBG;
- existem cinco aquisições por sistema;
- 4-EM apresenta quatro marcadores e 7-EM apresenta sete;
- as métricas são iguais às tabelas finais do artigo;
- as vistas 3D, XY, XZ e YZ funcionam;
- os downloads abrem corretamente.

## 3. Criar o repositório no GitHub

1. Entrar em GitHub e selecionar **New repository**.
2. Usar um nome como `centerline-reconstruction-supplement`.
3. Selecionar **Public**. O GitHub Pages ficará acessível publicamente.
4. Não adicionar README ou licença pelo formulário, porque estes ficheiros já existem.
5. Copiar o URL do repositório.

No PowerShell:

```powershell
git init
git add .
git commit -m "Publish interactive centerline reconstruction supplement"
git branch -M main
git remote add origin https://github.com/UTILIZADOR/centerline-reconstruction-supplement.git
git push -u origin main
```

Substituir `UTILIZADOR` pelo utilizador ou organização GitHub.

## 4. Ativar GitHub Pages

1. Abrir **Settings > Pages** no repositório.
2. Em **Build and deployment**, escolher **GitHub Actions**.
3. Abrir o separador **Actions** e aguardar a conclusão do workflow.
4. O endereço será semelhante a:

```text
https://UTILIZADOR.github.io/centerline-reconstruction-supplement/
```

Testar o endereço numa janela privada do browser.

## 5. Criar uma versão citável

1. Rever todos os ficheiros públicos e o `checksums.sha256`.
2. No GitHub, selecionar **Releases > Draft a new release**.
3. Criar a tag `v1.0.0` e publicar a release.
4. Evitar alterar esta release depois de citada. Correções devem originar `v1.0.1` ou `v1.1.0`.

## 6. Arquivar no Zenodo

1. Entrar no Zenodo com a conta GitHub.
2. Autorizar a integração GitHub e selecionar o repositório.
3. Criar ou importar a release `v1.0.0`.
4. Rever autores, afiliações, palavras-chave e licença.
5. Reservar ou publicar o DOI.
6. Copiar o DOI para `CITATION.cff`, `README.md` e para o manuscrito.
7. Fazer novo commit apenas para atualizar a informação de citação, se necessário.

Para dados grandes ou STEP que não devam integrar o Git, anexar os ficheiros à versão Zenodo e manter no GitHub Pages uma ligação explícita para o DOI.

## 7. Referenciar no artigo

Sugestão de texto:

> The aligned centerlines, ground-truth CAD models, acquisition-level metrics, and an interactive 3D pointwise-error viewer are available in the accompanying reproducibility repository and archived dataset (URL and DOI).

Na legenda da figura com heatmap:

> An interactive rotatable 3D version, including all five acquisitions, is available in the online supplement.

Também pode ser colocado um QR code discreto no material suplementar, mas o artigo deve conter sempre o URL e o DOI em texto.

## 8. Atualizações futuras

Sempre que os dados forem alterados:

```powershell
python scripts/export_dataset.py
npm run build
git add .
git commit -m "Update interactive dataset"
git push
```

Antes de publicar, confirmar que a versão do dataset em `package.json`, `CITATION.cff` e `public/data/manifest.json` é coerente.
