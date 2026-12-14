# Testes de Carga e Estresse no Apache JMeter — MedAgenda

Este diretório contém os planos de teste e resultados executados no **Apache JMeter 5.6.3** para a entrega final da disciplina de Testes de Software (UNIFACISA 2026.2).

## Estrutura

- `usuarios.csv` — massa de dados com as 8 contas ativas do seed (`1` secretária, `3` médicos e `4` pacientes, no formato `email,senha`, sem incluir administrador nem conta desativada, conforme o Passo 4 do guia) utilizada pelos Thread Groups.
- `carga.jmx` — Teste de Carga (50 usuários virtuais, ramp-up 60 s, duração total 300 s) validando o **RNF03** (`p95 < 800 ms` e taxa de erros `< 1%` em horários livres e agenda do dia).
- `stress.jmx` — Teste de Estresse em degraus (`50 -> 100 -> 200 -> 400 -> 600 -> 800` usuários virtuais, 2 min por degrau, + 3 min de recuperação a 50 usuários; total ~15 min) utilizando 6 `ThreadGroup`s configurados com `Startup delay` e `Duration`, conforme o Passo 9 do guia.
- `resultados/` — logs `.jtl` (`carga.jtl`, `stress.jtl`) e telemetria `docker_stats_stress.txt`.
- `relatorios/` — relatórios HTML completos gerados automaticamente pelo JMeter (`relatorios/carga/index.html` e `relatorios/stress/index.html`).

## Pré-requisitos

1. MedAgenda em execução via Docker Compose (`http://localhost:8080` e `http://localhost:3000`):
   ```powershell
   docker compose up --build -d
   docker compose exec api npm run seed
   ```
2. Java JDK 21+ e Apache JMeter 5.6.3 instalados (ex.: `C:\ferramentas\apache-jmeter-5.6.3\bin\jmeter.bat`).

## Execução em Modo Não-GUI

Entre na pasta `jmeter` do repositório para que os planos encontrem o arquivo `usuarios.csv` no mesmo diretório:

```powershell
cd .\jmeter
```

### 1. Teste de Carga (5 minutos)
```powershell
C:\ferramentas\apache-jmeter-5.6.3\bin\jmeter.bat -n `
  -t .\carga.jmx `
  -l .\resultados\carga.jtl `
  -f -e -o .\relatorios\carga `
  -Jjmeter.reportgenerator.overall_granularity=5000
```

### 2. Teste de Estresse (~15 minutos)
Antes do estresse, execute `docker compose exec api npm run seed` na raiz do projeto e monitore os contêineres com `docker stats`:
```powershell
C:\ferramentas\apache-jmeter-5.6.3\bin\jmeter.bat -n `
  -t .\stress.jmx `
  -l .\resultados\stress.jtl `
  -f -e -o .\relatorios\stress `
  -Jjmeter.reportgenerator.overall_granularity=10000
```

## Visualização dos Relatórios

Abra no navegador os arquivos:
- `jmeter/relatorios/carga/index.html`
- `jmeter/relatorios/stress/index.html`
