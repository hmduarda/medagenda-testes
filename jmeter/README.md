# Testes de Carga e Estresse no Apache JMeter — MedAgenda

Este diretório contém os planos de teste e resultados executados no **Apache JMeter 5.6.3** para a entrega final da disciplina de Testes de Software (UNIFACISA 2026.2).

## Estrutura

- `usuarios.csv` — massa de dados com os 10 pacientes do seed (`email,senha`) utilizada pelos Thread Groups.
- `carga.jmx` — Teste de Carga (50 usuários virtuais, ramp-up 60 s, duração total 300 s) validando o **RNF03** (`p95 <= 500 ms` e `0%` de erro em horários livres e agenda do dia).
- `stress.jmx` — Teste de Estresse em degraus (`50 -> 100 -> 200 -> 400 -> 600 -> 800` usuários virtuais, 2 min por degrau, + 3 min de recuperação a 50 usuários; total ~15 min) utilizando `OpenModelThreadGroup`.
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

### 1. Teste de Carga (5 minutos)
```powershell
C:\ferramentas\apache-jmeter-5.6.3\bin\jmeter.bat -n `
  -t .\jmeter\carga.jmx `
  -l .\jmeter\resultados\carga.jtl `
  -e -o .\jmeter\relatorios\carga
```

### 2. Teste de Estresse (~15 minutos)
Antes do estresse, reinicie os containers ou reexecute `npm run seed` se desejar estado limpo:
```powershell
C:\ferramentas\apache-jmeter-5.6.3\bin\jmeter.bat -n `
  -t .\jmeter\stress.jmx `
  -l .\jmeter\resultados\stress.jtl `
  -e -o .\jmeter\relatorios\stress
```

## Visualização dos Relatórios

Abra no navegador os arquivos:
- `jmeter/relatorios/carga/index.html`
- `jmeter/relatorios/stress/index.html`
