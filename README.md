[![Download para Windows](https://img.shields.io/badge/Download-Windows-blue?style=for-the-badge&logo=windows)](https://github.com/Einstennn/EnguiaPlaning/releases/latest)

# EnguiaPlaning v1.0.0

Ferramenta computacional acadêmica em Python para auxílio ao projeto propulsivo preliminar de embarcações de planeio de pequeno porte equipadas com motores de popa. Desenvolvida no contexto de Trabalho de Conclusão de Curso em Engenharia Naval (UFPA).

A aplicação integra o método de Savitsky (1964), resistências complementares, estabilidade dinâmica longitudinal, desempenho de propulsores da série B de Wageningen, critério de cavitação de Burrill e comparação dos limites nominais do motor e da transmissão. A interface desktop utiliza CustomTkinter e Tkinter; os cálculos são locais.

## Instalação e execução

Requer Python 3.10 ou superior com Tcl/Tk. Recomenda-se um ambiente virtual (`python -m venv .venv`). No Windows, a instalação padrão do Python inclui Tcl/Tk; em Linux, pode ser necessário instalar o pacote `python3-tk` do sistema.

```bash
python -m pip install -r requirements.txt
python app.py
```

No Windows, pode-se alternativamente executar `instalar_dependencias.bat` e, em seguida, `iniciar_windows.bat`. A instalação das dependências requer acesso ao índice de pacotes; depois disso, a aplicação funciona localmente sem internet.

## Organização do repositório

| Arquivo ou pasta | Finalidade |
|---|---|
| `model.py` | Núcleo matemático, resolução numérica e diagnósticos. |
| `coefficients.json` | Coeficientes e expoentes da série B de Wageningen. |
| `app.py` | Interface gráfica e exportação de resultados. |
| `ui_data.py` | Campos de entrada, conversões e apresentação dos resultados. |
| `assets/logo.png` | Recurso visual utilizado pela interface. |
| `test_model.py`, `test_ui_data.py` | Testes automatizados do núcleo e da camada de apresentação. |
| `smoke_gui.py` | Teste local de integração da interface. |
| `requirements.txt` | Dependências da aplicação. |
| `requirements-tools.txt` | Dependências opcionais das rotinas de pesquisa. |
| `tools/` | Scripts auxiliares de reprodução dos gráficos e análises do TCC. |
| `.gitignore` | Exclusão de caches, ambientes e resultados gerados. |

A versão de distribuição é **1.0.0**. Os campos `version=2.0` (núcleo) e `interface_version=2.1-desktop` são identificadores históricos do formato do memorial, preservados por compatibilidade. A exportação pela interface inclui `software_version=1.0.0`.

## Utilização

Selecione o tipo de análise (Savitsky, resistência total, integrada ou personalizada), preencha os parâmetros e execute o cálculo. Os módulos de motor e cavitação dependem do propulsor. A varredura opcional compreende 21 pontos de 75% a 125% da velocidade de projeto; não constitui previsão de velocidade máxima. Os resultados podem ser exportados em JSON. Entradas modificadas invalidam o cálculo anterior. LOA, LWL e calado são opcionais; a ausência de LWL impede a verificação do limite geométrico.

## Condição de referência do TCC

Os valores iniciais de `Inputs()` correspondem à condição de estudo do Projeto Enguia (22 nós). Com todos os módulos ativos, esperam-se os resultados seguintes, arredondados.

| Grandeza | Valor |
|---|---:|
| Trim de equilíbrio | 4,017° |
| Comprimento molhado relativo | 3,7863 |
| Resistência total | 2.664,31 N |
| Potência efetiva | 30,15 kW |
| Eficiência em águas abertas | 71,39% |
| Rotação do propulsor | 2.158,59 rpm |
| Potência entregue | 42,24 kW |
| Rotação requerida do motor | 6.476 rpm |
| Torque requerido do motor | 64,21 N·m |
| Potência requerida do motor | 43,54 kW |
| Número de cavitação | 0,23138 |
| Coeficiente de carregamento | 0,10266 |

Para motores de popa, os valores adotados de w = 0,03, t = 0 e ηR = 0,97 são coerentes com os valores típicos de Blount e Bartee (1997, Tabela 1); não são coeficientes medidos para esta embarcação.

## Reproduzir Savitsky (1964), Tabela 1

Selecione **Savitsky (1964)**; deixe LOA, LWL e calado em branco. Informe os valores abaixo. A interface aceita ponto ou vírgula como separador decimal (não utilize separador de milhares).

| Entrada | Valor |
|---|---:|
| Boca (m) | 4.2672 |
| LCG (m) | 8.8392 |
| VCG (m) | 0.6096 |
| Deadrise (°) | 10 |
| Braço f (m) | 0.1524 |
| Ângulo do eixo (°) | 4 |
| Velocidade (kn) | 39.99269114 |
| Massa (kg) | 27193.60827 |
| ρ água (kg/m³) | 999.835 |
| ν água (m²/s) | 9.290304e-7 |
| g (m/s²) | 9.81456 |
| Rugosidade ΔCf | 0.0004 |

A viscosidade foi inferida do exemplo original. Resultado de referência: trim 2.263°, resistência 39.406 kN e potência efetiva 810.75 kW, com linha ITTC-1957 (não Schoenherr). O Caso 2 exige impor braços de momento nulos; não há modo próprio nesta versão.

## Verificação computacional

```bash
python -m unittest -v
```

Na revisão desta distribuição, os 25 testes automatizados passaram em Python 3.13, incluindo as 80 combinações válidas de módulos, reprodução do caso nominal do TCC, exemplo de Savitsky, tratamento de entradas e verificações dos limites. Os testes do caso nominal usam os valores arredondados do estudo de caso; são testes de regressão, não uma validação independente da física do modelo.

O teste gráfico exige CustomTkinter e uma sessão gráfica:

```bash
python smoke_gui.py
```

A execução gráfica completa não foi verificada no ambiente da revisão porque a dependência CustomTkinter não pôde ser instalada. Execute esse teste localmente antes de publicar a versão.

## Reprodução das análises complementares

Execute os comandos na raiz do repositório. A análise de sensibilidade numérica usa somente a biblioteca padrão e o núcleo original; as opções gráficas e sobreposições exigem dependências adicionais:

```bash
python -m pip install -r requirements-tools.txt
python -m tools.sensibilidade --grafico
python -m tools.gerar_graficos --defaults
python -m tools.gerar_graficos --json caminho/do/memorial.json
python -m tools.verificar_wageningen caminho/diagrama_birk.png
python -m tools.sobrepor_porpoising "caminho/Savitsky1964.pdf"
```

A análise de sensibilidade gera 25 condições distintas, com massa, LCG, diâmetro (P/D constante), razão de área expandida, relação de transmissão e eficiência rotativa relativa (0,97–1,01). Gera também os valores críticos por bisseção. A execução de revisão resultou em 14 condições com todos os critérios computacionais atendidos. Os resultados são exportados em `resultados/` (ignorado pelo Git). Os gráficos de comparação dependem dos recortes originais de Birk (2019) e Savitsky (1964), fornecidos pelo usuário; as imagens e o PDF de terceiros não são distribuídos. A rotina de porpoising usa coordenadas específicas do PDF digitalizado de referência e exige a mesma paginação/diagrama.

## Rastreabilidade

| Função | Aba fonte |
|---|---|
| Inputs | 01_Dados de Entrada; coeficientes adicionais das abas 02, 05, 06 e 08 |
| savitsky | 02_Método de Savitsky (1964), especialmente I4:I7, G13:G26, B32:M32 |
| porpoising | 03_Estabilidade dinâmica, B11:H25 |
| resistances | 04_Resistência de Whisker Spray I4:I13; 05_Resistência aerodinâmica I4:I8; 06_Resistência de apêndicie G3:G16; 07_Resistência Total |
| interaction | 08_Interação Casco-Propulsor, G4:G23 (não a aba antiga 06_Hull-Propeller Interaction) |
| propeller | TAB.01 e TAB.03, ponto de operação, curva de carga e correção de Reynolds |
| cavitation | 09_Análise de Cavitação, G4:G36 |

## Hipóteses e limites de aplicação

- Equilíbrio do casco de Savitsky (1964) resolvido antes da adição das resistências de spray, ar e rabeta; os momentos adicionais não são realimentados no equilíbrio de trim.
- Bisseção após varredura de trim entre 2° e 15° e de J entre 0,01 e 1,50, com passo de 0,01. O programa exige uma única raiz detectada; raízes sem mudança de sinal podem não ser identificadas.
- Linha de correlação ITTC-1957. O modelo hidrodinâmico adota 0,5 ≤ λ ≤ 4, 0,6 ≤ Cv ≤ 13 e demais verificações geométricas implementadas. Resultados extrapolados não constituem previsões validadas.
- O critério de porpoising usa regressões de curvas de referência; não substitui uma avaliação completa da estabilidade dinâmica. Os domínios das regressões são verificados. Para β = 0, o cálculo de whisker spray retorna zero, mas sinaliza condição fora do domínio dessa formulação.
- Vento positivo é de proa. O calado estático é registrado, mas não utilizado diretamente nas equações. As propriedades dos fluidos e a pressão de vapor são fornecidas pelo usuário.
- Série B de Wageningen, propulsor convencional de passo fixo; correções de Reynolds aplicadas acima de 2 × 10⁶ e até 2 × 10⁹. As regressões e aproximações são reproduzidas conforme o modelo implementado no TCC. Não inclui otimização automática.
- O critério de Burrill não corrige KT/KQ por perdas de cavitação. A imersão geométrica não comprova ausência de ventilação. A área expandida mínima estimada vale para o ponto de operação calculado; alterar a área exige novo cálculo.
- A comparação motor–propulsor supõe um motor por hélice e potência mecânica por motor (1 hp = 745,699872 W). Os limites individuais não garantem torque e potência simultâneos na rotação requerida. Não estima consumo elétrico, baterias ou autonomia.

**Verificação computacional não equivale a validação experimental.** A ferramenta destina-se ao projeto preliminar e não substitui ensaios, análises de maior fidelidade ou procedimentos de certificação naval.

## Referências de base

- SAVITSKY, D. Hydrodynamic Design of Planing Hulls. Marine Technology, v. 1, n. 1, p. 71–95, 1964.
- SAVITSKY, D.; DELORME, M. F.; DATLA, R. Inclusion of Whisker Spray Drag in Performance Prediction Method for High-Speed Planing Hulls. Marine Technology, v. 44, n. 1, p. 35–56, 2007.
- OOSTERVELD, M. W. C.; VAN OOSSANEN, P. Further computer-analyzed data of the Wageningen B-screw series. International Shipbuilding Progress, v. 22, n. 251, p. 251–262, 1975.
- BLOUNT, D. L.; BARTEE, R. J. Design of Propulsion Systems for High-Speed Craft. Marine Technology and SNAME News, v. 34, n. 4, p. 276–292, 1997. DOI: 10.5957/mt1.1997.34.4.276.
- KATAYAMA, T.; KANEKO, T.; HORI, Y. Development of Estimation Method of Running Performance for Planing Craft with Outboard Engine. Journal of the Japan Society of Naval Architects and Ocean Engineers, v. 5, p. 195–203, 2007.
- BIRK, L. Fundamentals of Ship Hydrodynamics: Fluid Mechanics, Ship Resistance and Propulsion. Wiley, 2019.
- BAGGIO, A. T. Procedimento para seleção otimizada de um propulsor da série Gawn-Burrill: estudo de caso Babitonga. TCC (Engenharia Naval), UFSC, 2024.

A planilha `01_SAVITSKY METHOD AND PROPELLER - v2.xlsm` foi utilizada no desenvolvimento; não é necessária para executar o programa e não é distribuída neste pacote.

## Citação e direitos

Ao utilizar a ferramenta em trabalho acadêmico, cite o EnguiaPlaning v1.0.0, o TCC correspondente e as referências dos modelos empregados. A licença de distribuição ainda deve ser definida pelo titular dos direitos. A publicação em repositório público, por si só, não constitui uma licença de reutilização.

## Download — Versão executável para Windows

O EnguiaPlaning está disponível em formato executável
na seção Releases deste repositório.

Para utilizar o programa:

1. Baixe o arquivo EnguiaPlaning-Windows.zip.
2. Extraia todo o conteúdo para uma pasta.
3. Execute o arquivo EnguiaPlaning.exe.

Não é necessária a instalação prévia do Python.

## Geração do executável

O executável é gerado mediante o empacotamento do código
Python, das dependências e dos recursos auxiliares,
utilizando o PyInstaller.

Para gerar uma nova versão no Windows, execute:

gerar_executavel.bat

Os arquivos serão disponibilizados no diretório:

dist/EnguiaPlaning/