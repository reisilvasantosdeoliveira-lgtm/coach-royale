# Coach Royale

**Em desenvolvimento.** O Coach Royale é um projeto experimental para estudar decisões em Clash Royale. Ele lê estados ou quadros fornecidos pelo usuário e devolve sugestões explicáveis. Esta edição de colaboração roda localmente e trabalha com arquivos.

- **Arena 1×1:** recomenda uma ação a partir da mão, do elixir, das torres e da ameaça informados em JSON.
- **Merge Tactics:** tenta ler a fase da rodada, as ofertas, os custos, o elixir e o indicador de fusão. A cobertura depende das referências locais e o leitor atual espera o formato 540 × 960.
- **Histórico:** o módulo `merge_history.py` pode registrar o que foi reconhecido e a dica exibida durante uma sessão.

## Rodar

Use Python 3.11 ou 3.12. Na pasta do projeto:

```powershell
python coach.py snapshot exemplo-1x1.json
python -m unittest -v
```

O exemplo usa um estado fictício. Para testar visão computacional, instale as dependências em um ambiente virtual à parte e use imagens e referências às quais você tenha acesso autorizado.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe coach.py merge local/loja.png --referencias local/referencias.npz
.venv\Scripts\python.exe -m unittest -v
```

O arquivo NPZ contém matrizes sem objetos serializados. As chaves aceitas são `phase:loja`, `phase:batalha`, `card:NOME`, `cost:POSIÇÃO:VALOR` e `budget:VALOR`. As posições começam em zero. As funções de recorte estão em `merge_tactics_coach.py`. Os testes de visão usam dados sintéticos.

A instalação pessoal do Coach, a interface ligada ao emulador, as imagens e os pacotes de terceiros ficam fora desta edição. O pacote não exige credenciais, não controla o jogo e não inclui modelos nem dados de partidas.

## Contribuir

As tarefas iniciais e os critérios de validação estão em [CONTRIBUTING.md](CONTRIBUTING.md).

A licença do código próprio ainda precisa ser escolhida pelo responsável pelo projeto antes da publicação. O projeto é independente e não é afiliado à Supercell.
