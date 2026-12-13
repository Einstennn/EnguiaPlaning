# EnguiaPlaning

[![Download para Windows](https://img.shields.io/badge/Download-Windows-blue?style=for-the-badge&logo=windows)](https://github.com/Einstennn/EnguiaPlaning/releases/latest)

Ferramenta computacional para análise da resistência ao avanço e do desempenho propulsivo de embarcações de planeio de pequeno porte equipadas com motores de popa. Desenvolvida em Python no âmbito do Trabalho de Conclusão de Curso em Engenharia Naval da Universidade Federal do Pará (UFPA), a partir de demandas de projeto do Projeto Enguia.

**Autor:** Antonio Alberth dos Santos da Rocha  
**Orientador:** Prof. Dr. Pedro Igor Dias Lameira  
**Coorientador:** Prof. M.Sc. Emannuel Sant’thiago Pereira Loureiro  
**Ano:** 2026

## Download e execução no Windows

Acesse a seção [Releases](https://github.com/Einstennn/EnguiaPlaning/releases/latest) para obter o pacote executável para Windows.

1. Baixe o arquivo ZIP do programa na seção **Assets** da publicação (não o arquivo automático `Source code`).
2. Extraia todo o conteúdo do ZIP para uma pasta local.
3. Abra `EnguiaPlaning.exe`.

O pacote gerado com PyInstaller no modo `--onedir` inclui o executável e suas dependências. Mantenha a pasta `_internal` junto ao arquivo `.exe`. Não é necessário instalar o Python para utilizar esse pacote.

## Funcionalidades

- Estimativa da resistência ao avanço pelo método de Savitsky (1964), incluindo trim de equilíbrio e superfície molhada.
- Resistências complementares: *whisker spray*, resistência aerodinâmica e resistência da unidade inferior dos motores de popa.
- Avaliação da estabilidade dinâmica longitudinal (*porpoising*).
- Interação casco–propulsor e determinação do ponto de operação do hélice pela série B de Wageningen.
- Avaliação preliminar da cavitação pelo critério de Burrill (limite de 5% no dorso das pás).
- Compatibilização com os limites nominais do motor e da transmissão mecânica.
- Gráficos, verificações de projeto e exportação do memorial de cálculo em JSON.

## Utilização

A interface permite selecionar quatro configurações de análise:

| Configuração | Escopo |
|---|---|
| Savitsky (1964) | Método original e estabilidade dinâmica longitudinal. |
| Resistência total | Savitsky, estabilidade e resistências complementares. |
| Análise integrada | Todos os módulos de cálculo. |
| Personalizada | Seleção dos módulos conforme os dados de projeto. |

Preencha os parâmetros nos campos de entrada, observando as unidades indicadas, e clique em **Calcular análise**. Os campos aceitam ponto ou vírgula como separador decimal, sem separador de milhares. Os módulos de motor e cavitação dependem da análise do propulsor. LOA, LWL e calado são opcionais; sem LWL, o limite geométrico do comprimento molhado não é verificado.

Os resultados são apresentados nas abas **Visão geral**, **Hidrodinâmica**, **Propulsor**, **Cavitação** e **Memorial**. A varredura opcional calcula resistência, potência efetiva e trim em 21 velocidades, de 75% a 125% da velocidade de projeto, sem constituir previsão de velocidade máxima. Alterar os dados de entrada invalida o resultado anterior. Use **Exportar JSON** para salvar o memorial.

## Condição de referência do TCC

Os valores iniciais (`Inputs()`) correspondem à embarcação do Projeto Enguia, à velocidade de 22 nós e com todos os módulos ativos. Os seguintes resultados foram reproduzidos pelo núcleo matemático:

| Grandeza | Valor |
|---|---:|
| Trim de equilíbrio | 4,017° |
| Comprimento molhado relativo | 3,7863 |
| Resistência total | 2.664,31 N |
| Potência efetiva | 30,15 kW |
| Eficiência em águas abertas | 71,39% |
| Rotação do propulsor | 2.158,59 rpm |
| Reynolds do propulsor em 0,75R | 4,763 × 10⁶ |
| Potência entregue ao propulsor | 42,24 kW |
| Rotação requerida do motor | 6.476 rpm |
| Torque requerido do motor | 64,21 N·m |
| Potência mecânica requerida do motor | 43,54 kW |
| Número de cavitação | 0,23138 |
| Coeficiente de carregamento | 0,10266 |
| Limite de carregamento (Burrill, 5%) | 0,10581 |

O diagnóstico é de atendimento preliminar aos critérios ativos. Os valores de esteira (w = 0,03), dedução de empuxo (t = 0) e eficiência rotativa relativa (ηR = 0,97) são hipóteses de análise baseadas em valores típicos de Blount e Bartee (1997, Tabela 1), não medições específicas da embarcação. As correções de Reynolds da série B são aplicadas na condição nominal.

## Execução pelo código-fonte

Requer Python 3.10 ou superior com Tcl/Tk. A interface utiliza CustomTkinter, Pillow e Matplotlib. No Linux, pode ser necessário instalar o pacote de sistema `python3-tk`.

Na raiz do repositório, instale as dependências e execute:

```bash
python -m pip install -r requirements.txt
python app.py
```

Recomenda-se um ambiente virtual para desenvolvimento. No Windows, também é possível utilizar `instalar_dependencias.bat` e `iniciar_windows.bat`. Após a instalação, os cálculos são executados localmente, sem conexão à internet.

### Geração do executável (Windows)

Com as dependências instaladas, execute no terminal:

```powershell
python -m pip install "pyinstaller>=6,<7"
python -m PyInstaller --noconfirm --clean --onedir --windowed --name EnguiaPlaning --collect-data customtkinter --add-data "coefficients.json:." --add-data "assets:assets" app.py
```

Caso o script `gerar_executavel.bat` esteja disponível no repositório, ele pode ser utilizado para automatizar o empacotamento. Para incorporar um ícone personalizado, acrescente `--icon "assets/logo_light.ico"` ao comando, desde que o arquivo exista.

O programa será gerado em `dist/EnguiaPlaning/`. Para distribuir, compacte a pasta completa e publique o ZIP como um arquivo da Release correspondente ao código-fonte utilizado na compilação.

## Organização do repositório

| Arquivo ou pasta | Finalidade |
|---|---|
| `app.py` | Interface gráfica, gráficos e exportação do memorial. |
| `model.py` | Modelos matemáticos, resolução numérica e diagnósticos. |
| `ui_data.py` | Campos de entrada, conversões e apresentação dos resultados. |
| `coefficients.json` | Coeficientes e expoentes da série B de Wageningen. |
| `assets/` | Recursos visuais da interface e, quando disponível, ícone do executável. |
| `requirements.txt` | Dependências da aplicação. |
| `instalar_dependencias.bat` | Instalação das dependências no Windows. |
| `iniciar_windows.bat` | Inicialização do programa pelo código-fonte no Windows. |
| `test_model.py`, `test_ui_data.py` | Testes automatizados. |
| `smoke_gui.py` | Teste local de integração da interface. |
| `.gitignore` | Exclusão de caches, ambientes e arquivos gerados. |

## Verificação computacional

```bash
python -m unittest -v
```

Na revisão do código-fonte de referência, os 25 testes automatizados foram aprovados em Python 3.13.5, incluindo a condição nominal do TCC, o exemplo de Savitsky, as 80 configurações válidas dos módulos, o tratamento de entradas e as verificações de limites. Esses testes são de verificação e regressão, não de validação experimental independente.

Para testar a interface em uma sessão gráfica com as dependências instaladas:

```bash
python smoke_gui.py
```

## Hipóteses e limites de aplicação

- O equilíbrio de trim é resolvido pela formulação simplificada de Savitsky (1964) antes de adicionar as resistências complementares; seus momentos não são realimentados no equilíbrio. Adota-se a linha de correlação ITTC-1957 para o atrito.
- A solução numérica utiliza varredura e bisseção, com trim entre 2° e 15° e J entre 0,01 e 1,50 (passo de 0,01). O programa exige uma única raiz detectada; raízes sem mudança de sinal podem não ser identificadas.
- Limites de verificação do casco implementados: 0,5 ≤ λ ≤ 4, 0,6 ≤ Cv ≤ 13, deadrise de entrada entre 0° e 30° e comprimentos molhados geometricamente consistentes. A regressão de *porpoising* tem domínio próprio: 0,13 ≤ √(CLβ/2) ≤ 0,30 e 0° ≤ β ≤ 20°.
- Para β = 0°, o cálculo de *whisker spray* retorna zero e sinaliza condição fora do domínio da formulação. O vento positivo é de proa (em nós); o calado estático não é utilizado diretamente nas equações.
- Série B de Wageningen: hélices convencionais totalmente submersos, de passo fixo; 0,60 ≤ P/D ≤ 1,40. A faixa de área expandida depende do número de pás:

| Número de pás | AE/A0 |
|---:|---:|
| 3 | 0,35–0,80 |
| 4 | 0,40–1,00 |
| 5 | 0,45–1,05 |
| 6 | 0,50–0,80 |
| 7 | 0,55–0,85 |

- Correções de Reynolds da série B aplicadas acima de 2 × 10⁶ e até 2 × 10⁹. Não há otimização automática de propulsores. As séries AEW/KCA e Newton-Rader, discutidas no TCC, não estão implementadas.
- O critério de Burrill utiliza a curva de 5% no dorso, com domínio de número de cavitação de 0,20 a 1,40. Não corrige diretamente os coeficientes de empuxo e torque por perdas decorrentes de cavitação. A imersão geométrica não garante ausência de ventilação. A área expandida mínima refere-se ao ponto de operação analisado; sua alteração exige novo cálculo.
- A comparação motor–propulsor considera um motor por hélice e potência mecânica nominal por motor. O atendimento isolado aos limites de rotação, potência e torque não assegura a disponibilidade simultânea dessas grandezas na rotação requerida. Não há estimativa de consumo elétrico, dimensionamento de baterias ou autonomia.

**A ferramenta destina-se às etapas preliminares do projeto propulsivo.** A verificação computacional não equivale à validação experimental integrada, e os resultados não substituem ensaios, análises de maior fidelidade ou procedimentos de certificação naval.

## Reprodução dos procedimentos de cálculo

<details>
<summary>Exemplo de Savitsky (1964) e rastreabilidade da planilha</summary>

### Reproduzir Savitsky (1964), Tabela 1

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

A viscosidade foi inferida do exemplo original. Resultado esperado da implementação com as entradas acima: trim 2.263°, resistência 39.406 kN e potência efetiva 810.75 kW, com linha ITTC-1957 (não Schoenherr). Não há modo específico para o caso em que todas as forças passam pelo centro de gravidade; a reprodução dessa condição requer a configuração dos braços de momento de acordo com a formulação.

A planilha `01_SAVITSKY METHOD AND PROPELLER - v2.xlsm` serviu de base ao desenvolvimento e não é necessária para executar a ferramenta. A correspondência abaixo foi registrada na documentação do projeto.

### Rastreabilidade dos modelos em relação à planilha

| Função | Aba fonte |
|---|---|
| Inputs | 01_Dados de Entrada; coeficientes adicionais das abas 02, 05, 06 e 08 |
| savitsky | 02_Método de Savitsky (1964), especialmente I4:I7, G13:G26, B32:M32 |
| porpoising | 03_Estabilidade dinâmica, B11:H25 |
| resistances | 04_Resistência de Whisker Spray I4:I13; 05_Resistência aerodinâmica I4:I8; 06_Resistência de apêndicie G3:G16; 07_Resistência Total |
| interaction | 08_Interação Casco-Propulsor, G4:G23 |
| propeller | TAB.01 e TAB.03, ponto de operação, curva de carga e correção de Reynolds |
| cavitation | 09_Análise de Cavitação, G4:G36 |

</details>

## Referências de base

- SAVITSKY, D. Hydrodynamic Design of Planing Hulls. Marine Technology, v. 1, p. 71–95, 1964.
- SAVITSKY, D.; DELORME, M. F.; DATLA, R. Inclusion of Whisker Spray Drag in Performance Prediction Method for High-Speed Planing Hulls. Marine Technology, v. 44, n. 1, p. 35–56, 2007.
- OOSTERVELD, M. W. C.; VAN OOSSANEN, P. Further computer-analyzed data of the Wageningen B-screw series. International Shipbuilding Progress, v. 22, n. 251, p. 251–262, 1975.
- BLOUNT, D. L.; BARTEE, R. J. Design of Propulsion Systems for High-Speed Craft. Marine Technology and SNAME News, v. 34, n. 4, p. 276–292, 1997. DOI: 10.5957/mt1.1997.34.4.276.
- KATAYAMA, T.; KANEKO, T.; HORI, Y. Development of Estimation Method of Running Performance for Planing Craft with Outboard Engine. Journal of the Japan Society of Naval Architects and Ocean Engineers, v. 5, p. 195–203, 2007.
- BIRK, L. Fundamentals of Ship Hydrodynamics: Fluid Mechanics, Ship Resistance and Propulsion. Wiley, 2019.
- BAGGIO, A. T. Procedimento para seleção otimizada de um propulsor da série Gawn-Burrill: estudo de caso Babitonga. TCC (Engenharia Naval), UFSC, 2024.

- CARLTON, J. S. Marine Propellers and Propulsion. 4. ed. Butterworth-Heinemann, 2019.

## Citação acadêmica e direitos

Sugestão de referência ao software (ajuste a versão de acordo com a tag efetivamente publicada e informe a data de acesso):

> ROCHA, Antonio Alberth dos Santos da. **EnguiaPlaning**. Versão 1.0.0. Belém, 2026. Software. Disponível em: https://github.com/Einstennn/EnguiaPlaning.

Em trabalhos acadêmicos, cite também o TCC correspondente e as publicações dos modelos matemáticos utilizados. A disponibilização pública do código-fonte não implica, por si só, autorização irrestrita de reutilização; observe os termos da licença, caso definida pelo titular dos direitos.
