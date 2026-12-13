# Catálogo completo dos 70 casos de teste executados (CT-001 a CT-070)

CATALOG = [
    # BLOCO 1: Autenticação, Contas e Perfil (CT-001 a CT-012)
    {
        "id": "CT-001", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF01.1, RF01.2, RNF02.4",
        "titulo": "Login válido retorna JWT com expiração de 8 horas e comportamento de logout",
        "tecnica": "Partição de equivalência (credenciais válidas)",
        "pre": "Banco restaurado com npm run seed; conta admin@medagenda.dev / Admin@2026 ativa.",
        "passos": "1. Enviar POST /api/auth/login com admin@medagenda.dev e Admin@2026.\n2. Decodificar o payload Base64 do token JWT retornado e verificar (exp - iat).\n3. Verificar estado de sessão ao sair (logout no cliente).",
        "esperado": "HTTP 200 com token JWT válido; expiração exata de 8 horas (exp - iat = 28800 s); cliente descarta sessão ao sair."
    },
    {
        "id": "CT-002", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF01.1, RN02, RNF01",
        "titulo": "Login aceita e-mail sem diferenciar maiúsculas de minúsculas e recusa senha errada",
        "tecnica": "Partição de equivalência (normalização de caixa e senha inválida)",
        "pre": "Banco restaurado com npm run seed; paciente ana.souza@email.dev ativa.",
        "passos": "1. Enviar POST /api/auth/login com ANA.SOUZA@EMAIL.DEV e Paciente@2026.\n2. Enviar POST /api/auth/login com ana.souza@email.dev e Errada@123.",
        "esperado": "Login com e-mail em maiúsculas retorna HTTP 200; senha incorreta retorna HTTP 401 com mensagem em português."
    },
    {
        "id": "CT-003", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RN04.1, RNF01",
        "titulo": "Conta desativada (ex-funcionário) não consegue entrar no sistema",
        "tecnica": "Partição de equivalência (usuário com ativo = false)",
        "pre": "Banco restaurado com npm run seed; conta pedro.santos@medagenda.dev com ativo = false.",
        "passos": "1. Enviar POST /api/auth/login com pedro.santos@medagenda.dev e Secretaria@2026.",
        "esperado": "Acesso recusado (HTTP 401 ou 403) sem emissão de token JWT."
    },
    {
        "id": "CT-004", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF02.3, RN04.2",
        "titulo": "Administrador não pode desativar a própria conta; ativar e desativar terceiros funciona",
        "tecnica": "Partição de equivalência (auto-desativação proibida vs. alteração de terceiro)",
        "pre": "Logado como admin@medagenda.dev; usuário pedro.santos cadastrado.",
        "passos": "1. Enviar PATCH /api/usuarios/:adminId/ativo com {ativo: false}.\n2. Enviar PATCH /api/usuarios/:pedroId/ativo com {ativo: true} e depois {ativo: false}.",
        "esperado": "Auto-desativação recusada com HTTP 422; ativação e desativação de terceiro retornam HTTP 200 atualizando ativo."
    },
    {
        "id": "CT-005", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF02.1, RN01.1, PM01",
        "titulo": "Somente o administrador cria contas; não é permitido criar outro administrador",
        "tecnica": "Tabela de decisão (perfil logado × perfil criado)",
        "pre": "Tokens válidos de Admin, Secretária, Médica e Paciente.",
        "passos": "1. Como Admin, enviar POST /api/usuarios com perfil='ADMIN'.\n2. Como Secretária, enviar POST /api/usuarios com perfil='PACIENTE' vinculado à ficha de Miguel.\n3. Como Médica e Paciente, enviar POST /api/usuarios.",
        "esperado": "Criação de 2º ADMIN recusada (HTTP 400/422); Secretária, Médica e Paciente recebem HTTP 403 em qualquer criação de conta."
    },
    {
        "id": "CT-006", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF02.1, RN01.2, RN02, RNF01",
        "titulo": "E-mail único (case-insensitive) e limite de no máximo uma conta por ficha de paciente",
        "tecnica": "Partição de equivalência (conflito de unicidade)",
        "pre": "Logado como admin@medagenda.dev; joana.lima@medagenda.dev e ficha de Ana já possuem conta.",
        "passos": "1. Enviar POST /api/usuarios com email='JOANA.LIMA@MEDAGENDA.DEV'.\n2. Enviar POST /api/usuarios criando segunda conta PACIENTE para o pacienteId de Ana Beatriz Souza.",
        "esperado": "Ambas as tentativas recusadas com HTTP 409 (conflito)."
    },
    {
        "id": "CT-007", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RN03, RF02.4, RF14.2",
        "titulo": "Regra de senha forte (mínimo 8 caracteres, maiúscula, minúscula e número) nos três fluxos",
        "tecnica": "Análise de valor limite (7 vs. 8 caracteres e classes inválidas)",
        "pre": "Logado como Admin e posteriormente como usuária criada.",
        "passos": "1. Criar conta com 7 chars ('Abc1234'), sem maiúscula ('abcd1234') e com 8 chars válidos ('Abc12345').\n2. Testar POST /api/usuarios/:id/senha (admin) com senha fraca 'fraca'.\n3. Testar PUT /api/perfil/senha com senha atual errada e com novaSenha fraca '123'.",
        "esperado": "7 chars, sem maiúscula, redefinição fraca, senha atual errada e troca para '123' no perfil recusados com HTTP 400; 8 chars válidos aceito (201)."
    },
    {
        "id": "CT-008", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF02.2, RN06",
        "titulo": "Validação dos dados obrigatórios do médico (CRM, valor > 0, duração e blocos de agenda)",
        "tecnica": "Partição de equivalência (campos válidos e inválidos do médico)",
        "pre": "Logado como admin@medagenda.dev.",
        "passos": "1. Enviar POST /api/usuarios (perfil MEDICO) com crm='12345', valorConsulta=0, duracaoConsulta=25 e agenda fim < início.\n2. Enviar POST /api/usuarios com crm='CRM/PB 99887', valorConsulta=180, duracaoConsulta=15 e agenda válida.",
        "esperado": "Cadastro inválido retorna HTTP 400 listando os erros de cada campo; cadastro válido retorna HTTP 201."
    },
    {
        "id": "CT-009", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF14.1, PM14, PM15",
        "titulo": "Alteração de Meu perfil e bloqueio de alteração de valor/agenda pelo próprio médico",
        "tecnica": "Tabela de decisão (perfil × campos editáveis)",
        "pre": "Tokens de Admin, Secretária, Médica Helena e Paciente Carlos.",
        "passos": "1. Como Dra. Helena, enviar PUT /api/perfil com {valorConsulta: 999}.\n2. Como Dra. Helena e Secretária, enviar PUT /api/usuarios/:helenaId com {valorConsulta: 999}.\n3. Como Carlos, enviar PUT /api/perfil alterando nome e telefone.",
        "esperado": "Médico e Secretária recebem 403 em /usuarios/:id e médico NÃO pode alterar valorConsulta em /perfil; Paciente altera nome/telefone (200)."
    },
    {
        "id": "CT-010", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RNF02.1, RNF02.3",
        "titulo": "Senhas salvas como hash bcrypt no MongoDB e mensagens de erro sem detalhes internos",
        "tecnica": "Suposição de erro (inspeção de persistência e payload malformado)",
        "pre": "Contêineres mongo e api ativos após seed.",
        "passos": "1. Consultar documento de admin@medagenda.dev no MongoDB verificando senhaHash.\n2. Listar GET /api/usuarios e conferir ausência de senhaHash no JSON.\n3. Enviar JSON malformado '{json-quebrado' para POST /api/auth/login.",
        "esperado": "MongoDB guarda hash bcrypt ($2...); API nunca retorna senhaHash; JSON inválido retorna HTTP 400 sem stack trace."
    },
    {
        "id": "CT-011", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RNF01",
        "titulo": "Conformidade dos códigos HTTP padrão da API (401, 403, 404)",
        "tecnica": "Partição de equivalência (erros de autenticação, autorização e recurso)",
        "pre": "API ativa em localhost:3000/api.",
        "passos": "1. Chamar GET /api/medicos sem Authorization e com token inválido.\n2. Chamar GET /api/relatorios/financeiro como Secretária.\n3. Chamar GET /api/consultas/id-malformado-123 e GET /api/consultas/000000000000000000000000 como Admin.",
        "esperado": "Respectivamente: HTTP 401, HTTP 401, HTTP 403, HTTP 404 e HTTP 404."
    },
    {
        "id": "CT-012", "bloco": "Bloco 1: Autenticação, Contas e Perfil",
        "req": "RF10",
        "titulo": "Painel inicial (GET /api/dashboard) retorna informações específicas para os 4 perfis",
        "tecnica": "Partição de equivalência (visão por perfil)",
        "pre": "Banco restaurado com seed; tokens dos 4 perfis.",
        "passos": "1. Chamar GET /api/dashboard para Admin, Secretária, Médica e Paciente.",
        "esperado": "HTTP 200 em todos os perfis com indicadores de clínica (Admin), confirmações/agenda (Secretária), atendimentos (Médica) e próximas consultas (Paciente)."
    },

    # BLOCO 2: Fichas de Pacientes, Permissões e Confiabilidade (CT-013 a CT-019)
    {
        "id": "CT-013", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RF03.1, RN05",
        "titulo": "Limites de tamanho do nome na ficha do paciente (2, 3, 120 e 121 caracteres)",
        "tecnica": "Análise de valor limite (mínimo 3 e máximo 120 caracteres)",
        "pre": "Logado como Secretária (joana.lima@medagenda.dev).",
        "passos": "1. Enviar POST /api/pacientes com nomes de 2, 3, 120 e 121 caracteres e CPFs válidos distintos.",
        "esperado": "2 e 121 caracteres recusados (HTTP 400); 3 e 120 caracteres aceitos (HTTP 201)."
    },
    {
        "id": "CT-014", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RF03.1, RN05, RNF01",
        "titulo": "Validação de CPF na ficha do paciente (dígito verificador, unicidade, formato e vazio)",
        "tecnica": "Partição de equivalência (exemplo oficial da técnica na Seção 2.2)",
        "pre": "Logado como Secretária; ficha de Ana Beatriz Souza já cadastrada.",
        "passos": "1. Cadastrar paciente com CPF válido inédito.\n2. Cadastrar com dígito verificador inválido ('123.456.789-00').\n3. Cadastrar repetindo o CPF de Ana.\n4. Cadastrar com formato errado ('123.ABC.789-0') e com CPF vazio.",
        "esperado": "Válido retorna 201; DV errado, formato errado e vazio retornam 400; CPF duplicado retorna 409."
    },
    {
        "id": "CT-015", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RF03.1, RN05",
        "titulo": "Data de nascimento não posterior a hoje, telefone no formato e convênio padrão Particular",
        "tecnica": "Partição de equivalência (data futura, telefone inválido, convênio omitido)",
        "pre": "Logado como Secretária.",
        "passos": "1. Enviar POST /api/pacientes com dataNascimento='2035-01-01'.\n2. Enviar com telefone='telefone-invalido'.\n3. Enviar com dados válidos omitindo o campo convenio.",
        "esperado": "Data futura recusada (400/422); telefone inválido recusado (400); omissão de convênio define 'Particular' por padrão (201)."
    },
    {
        "id": "CT-016", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RF03.2, RF03.3, PM03",
        "titulo": "Busca de fichas por nome e CPF, edição de ficha e restrição por perfil",
        "tecnica": "Partição de equivalência (busca por nome, CPF formatado e só dígitos)",
        "pre": "Logado como Secretária, Médica e Paciente.",
        "passos": "1. Como Secretária, buscar GET /api/pacientes?busca=Ana, com 3 dígitos, com 6 dígitos e com CPF formatado.\n2. Editar observações de Roberto via PUT /api/pacientes/:id.\n3. Tentar criar ficha como Médica e como Paciente.",
        "esperado": "Buscas por nome e CPF (com/sem pontuação) retornam Ana; edição retorna 200; Médica e Paciente recebem HTTP 403."
    },
    {
        "id": "CT-017", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "PM04, PM05, RNF02.2",
        "titulo": "Isolamento de fichas de pacientes e consultas entre perfis (visibilidade na API)",
        "tecnica": "Tabela de decisão (perfil × escopo de dados)",
        "pre": "Tokens de Ana (paciente), Carlos (paciente) e Dr. Ricardo.",
        "passos": "1. Como Ana, chamar GET /api/pacientes/eu e GET /api/pacientes.\n2. Como Ana, chamar GET /api/consultas?pacienteId=<id_de_Carlos>.\n3. Como Dr. Ricardo, chamar GET /api/consultas e conferir médicos retornados.",
        "esperado": "Ana vê apenas /pacientes/eu (200) e recebe 403 em /pacientes e ao consultar outro pacienteId; Dr. Ricardo vê apenas suas próprias consultas."
    },
    {
        "id": "CT-018", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RF04.1, RF04.2",
        "titulo": "Listagem de médicos ativos e horários livres em dia útil vs. fim de semana",
        "tecnica": "Partição de equivalência (dia com atendimento vs. dia sem agenda)",
        "pre": "Logado como Paciente Ana; Dra. Helena atende de seg a sex.",
        "passos": "1. Chamar GET /api/medicos/:helenaId/horarios?data=<próxima_segunda>.\n2. Chamar GET /api/medicos/:helenaId/horarios?data=<próximo_sábado>.",
        "esperado": "Dia útil retorna HTTP 200 com horários livres > 0; sábado retorna HTTP 200 com lista vazia []."
    },
    {
        "id": "CT-019", "bloco": "Bloco 2: Fichas de Pacientes, Permissões e Confiabilidade",
        "req": "RNF06",
        "titulo": "Confiabilidade contra duplo clique no botão Confirmar agendamento pela interface web",
        "tecnica": "Teste funcional E2E / Confiabilidade (ação repetida)",
        "pre": "Banco restaurado; paciente carlos.lima logado em http://localhost:8080 (Chromium).",
        "passos": "1. Abrir /consultas/nova, selecionar Dra. Helena e uma data útil futura.\n2. Selecionar o primeiro horário livre.\n3. Executar duplo clique rápido (dblclick) em 'Confirmar agendamento'.\n4. Consultar GET /api/consultas?data=<data>.",
        "esperado": "Apenas 1 consulta é criada para o horário escolhido; nenhuma operação duplicada é gravada."
    },

    # BLOCO 3: Regras de Agendamento, Retorno e Limites (CT-020 a CT-031)
    {
        "id": "CT-020", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RF05.1, RF05.2, RN07",
        "titulo": "Agendamento pela recepção em horário livre, encaixe e recusa em dia fora da agenda",
        "tecnica": "Partição de equivalência (dia na agenda vs. dia fora da agenda — exemplo Seção 2.2)",
        "pre": "Logado como Secretária joana.lima; Dr. Ricardo atende ter e qui.",
        "passos": "1. Agendar para Roberto em horário livre na terça-feira.\n2. Agendar encaixe às 12:15 na terça-feira para Miguel.\n3. Tentar agendar na segunda-feira às 09:00 para Dr. Ricardo.",
        "esperado": "Horário livre e encaixe retornam HTTP 201; dia fora da agenda retorna HTTP 422 ('Horário fora da agenda do médico')."
    },
    {
        "id": "CT-021", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN07",
        "titulo": "Limites temporais de agendamento: data passada e início + duração ultrapassando fim do bloco",
        "tecnica": "Análise de valor limite (fronteira do passado e fim do bloco da agenda)",
        "pre": "Logado como Secretária; Dra. Helena atende até 12:00 com duração de 30 min.",
        "passos": "1. Tentar agendar consulta em data passada (2026-10-01T09:00:00-03:00).\n2. Tentar agendar às 11:45 (término 12:15 > fim do bloco 12:00).",
        "esperado": "Ambas as tentativas recusadas com HTTP 422 por violação da RN07."
    },
    {
        "id": "CT-022", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN07, RNF01",
        "titulo": "Sobreposição total e parcial no mesmo médico e liberação de horário após cancelamento",
        "tecnica": "Partição de equivalência (conflito exato, conflito parcial e reuso após cancelamento)",
        "pre": "Logado como Secretária; Dr. Ricardo com consulta de 40 min às 10:00 (10:00–10:40).",
        "passos": "1. Tentar agendar outro paciente exatamente às 10:00.\n2. Tentar agendar outro paciente às 10:20 (sobreposição parcial).\n3. Cancelar a consulta das 10:00 e agendar novamente às 10:00.",
        "esperado": "Conflito exato e parcial recusados com HTTP 409; após cancelamento, horário das 10:00 volta a aceitar HTTP 201."
    },
    {
        "id": "CT-023", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RF06, RN08, PM06",
        "titulo": "Antecedência mínima de 2 horas para paciente pelo portal vs. recepção e bloqueio para médico",
        "tecnica": "Análise de valor limite (1h30 vs. 2h10 de antecedência)",
        "pre": "Médico de plantão 24h ativo; tokens de Paciente Carlos, Secretária e Médica.",
        "passos": "1. Como Carlos, tentar agendar para daqui a 1h30 (< 2h) e para daqui a 2h10 (> 2h).\n2. Como Secretária, agendar para daqui a 30 min.\n3. Como Médica, tentar agendar via POST /api/consultas.",
        "esperado": "Paciente < 2h recusado (422); Paciente > 2h aceito (201); Secretária sem restrição (201); Médico recusado (403)."
    },
    {
        "id": "CT-024", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN09",
        "titulo": "Limite máximo de 3 consultas futuras ativas (agendadas ou confirmadas) por paciente",
        "tecnica": "Análise de valor limite (3ª consulta aceita vs. 4ª consulta recusada)",
        "pre": "Paciente Luíza com 3 consultas futuras ativas (sendo 1 CONFIRMADA e 2 AGENDADAS); Ana com 3 no seed.",
        "passos": "1. Tentar agendar a 4ª consulta futura para Luíza (via recepção) e para Ana (via portal).",
        "esperado": "4ª consulta futura recusada com HTTP 422 em ambos os casos."
    },
    {
        "id": "CT-025", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN10.2",
        "titulo": "Tabela de decisão RN10 (Regra 1): Retorno gratuito aceito com consulta realizada há <= 30 dias",
        "tecnica": "Tabela de decisão (Regra 1: mesma médica = Sim, <= 30 dias = Sim)",
        "pre": "Paciente Patrícia com consulta REALIZADA há 15 dias com Dra. Helena.",
        "passos": "1. Enviar POST /api/consultas com tipo='RETORNO' para Patrícia com Dra. Helena.",
        "esperado": "HTTP 201 com valor = R$ 0,00."
    },
    {
        "id": "CT-026", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN10.2",
        "titulo": "Tabela de decisão RN10 (Regra 2): Retorno recusado quando última realizada passou de 30 dias",
        "tecnica": "Tabela de decisão (Regra 2: mesmo médico = Sim, <= 30 dias = Não)",
        "pre": "Paciente Patrícia com consulta REALIZADA há 35 dias com Dr. Ricardo.",
        "passos": "1. Enviar POST /api/consultas com tipo='RETORNO' para Patrícia com Dr. Ricardo.",
        "esperado": "HTTP 422 recusando o retorno por exceder 30 dias."
    },
    {
        "id": "CT-027", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN10.2",
        "titulo": "Tabela de decisão RN10 (Regra 3): Retorno recusado se consulta anterior foi FALTOU ou outro médico",
        "tecnica": "Tabela de decisão (Regra 3: não teve realizada com mesmo médico nos 30 dias)",
        "pre": "Paciente Thiago com apenas 1 consulta com status FALTOU há 5 dias com Dra. Helena e nenhuma com Dr. Ricardo.",
        "passos": "1. Tentar agendar tipo='RETORNO' para Thiago com Dra. Helena (status anterior FALTOU).\n2. Tentar agendar tipo='RETORNO' para Thiago com Dr. Ricardo (outro médico).",
        "esperado": "Ambas as tentativas recusadas com HTTP 422."
    },
    {
        "id": "CT-028", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RN10.1, RN10.2",
        "titulo": "Tabela de decisão RN10 (Regra 4): Primeira consulta cobra valor do médico e retorno sem histórico falha",
        "tecnica": "Tabela de decisão (Regra 4: sem histórico prévio)",
        "pre": "Paciente Thiago sem consulta realizada nos últimos 30 dias com Dr. Ricardo (valor R$ 350,00).",
        "passos": "1. Agendar tipo='PRIMEIRA' para Thiago com Dr. Ricardo.\n2. Confirmar recusa de tipo='RETORNO' sem histórico.",
        "esperado": "Primeira consulta criada (HTTP 201) com valor R$ 350,00; retorno sem histórico recusado (HTTP 422)."
    },
    {
        "id": "CT-029", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RF07.3, RN12, PM08",
        "titulo": "Limite de cancelamento pelo paciente (24h05 vs. 23h55 antes) e cancelamento pela recepção",
        "tecnica": "Análise de valor limite (24 horas de antecedência)",
        "pre": "Paciente Carlos com 2 consultas agendadas: uma a 24h05 e outra a 23h55.",
        "passos": "1. Como Carlos, enviar PATCH /api/consultas/:id1/cancelar (24h05).\n2. Como Carlos, enviar PATCH /api/consultas/:id2/cancelar (23h55).\n3. Como Secretária, cancelar consulta com < 24h.",
        "esperado": "Paciente a 24h05 aceito (200); Paciente a 23h55 recusado (422); Secretária cancela a qualquer momento (200)."
    },
    {
        "id": "CT-030", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RF07.1, RF07.2, PM07",
        "titulo": "Confirmação de consulta e registro de falta apenas após o horário marcado",
        "tecnica": "Partição de equivalência (recepção autorizada vs. médico proibido; falta futura vs. passada)",
        "pre": "Tokens de Secretária e Médica; 1 consulta futura e 1 consulta passada confirmada.",
        "passos": "1. Médica tentar confirmar consulta.\n2. Secretária confirmar consulta futura e tentar registrar falta antes do horário.\n3. Secretária registrar falta na consulta com horário já passado.",
        "esperado": "Médica recebe 403; confirmação pela Secretária retorna 200; falta futura recusada (422); falta após horário retorna 200 (FALTOU)."
    },
    {
        "id": "CT-031", "bloco": "Bloco 3: Regras de Agendamento, Retorno e Limites",
        "req": "RF06, RF07.3, RN12",
        "titulo": "Fluxo E2E no portal do paciente: agendar consulta e cancelar pela interface web",
        "tecnica": "Teste funcional E2E (Playwright Chromium)",
        "pre": "Banco restaurado; Carlos logado em http://localhost:8080.",
        "passos": "1. Acessar /consultas/nova, selecionar médico, dia útil futuro, horário livre e motivo.\n2. Clicar em 'Confirmar agendamento' e verificar redirecionamento.\n3. Clicar em 'Cancelar consulta', informar motivo e confirmar.",
        "esperado": "Consulta agendada e cancelada com atualização visual imediata para o status 'Cancelada'."
    },

    # BLOCO 4: Ciclo de Vida, Prontuário e PDFs (CT-032 a CT-040)
    {
        "id": "CT-032", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF08.1, RF08.3, RN11, PM09",
        "titulo": "Transições válidas do ciclo de vida: AGENDADA -> CONFIRMADA -> EM_ATENDIMENTO -> REALIZADA",
        "tecnica": "Transição de estados (caminho feliz completo)",
        "pre": "Consulta de hoje confirmada para Dra. Helena.",
        "passos": "1. Secretária tentar iniciar atendimento.\n2. Dra. Helena iniciar atendimento, salvar prontuário com diagnóstico e finalizar atendimento.",
        "esperado": "Secretária recebe 403; Dra. Helena transita para EM_ATENDIMENTO (200) e REALIZADA (200)."
    },
    {
        "id": "CT-033", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RN11",
        "titulo": "Transições proibidas antes do atendimento: iniciar AGENDADA, iniciar em outro dia e finalizar sem diagnóstico",
        "tecnica": "Transição de estados (transições proibidas de entrada e saída)",
        "pre": "1 consulta AGENDADA hoje, 1 consulta CONFIRMADA para dia futuro e 1 EM_ATENDIMENTO sem diagnóstico.",
        "passos": "1. Tentar iniciar consulta ainda AGENDADA.\n2. Tentar iniciar consulta CONFIRMADA de um dia futuro (não hoje).\n3. Tentar finalizar consulta EM_ATENDIMENTO sem preencher diagnóstico.",
        "esperado": "Todas as 3 transições proibidas recusadas com HTTP 422."
    },
    {
        "id": "CT-034", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RN11",
        "titulo": "Estado final REALIZADA não pode sofrer novas alterações (confirmar, falta ou cancelar)",
        "tecnica": "Transição de estados (imutabilidade de estado final)",
        "pre": "Consulta em estado REALIZADA.",
        "passos": "1. Enviar PATCH /confirmar, PATCH /falta e PATCH /cancelar para a consulta REALIZADA.",
        "esperado": "Todas as ações recusadas com HTTP 422 mantendo o status REALIZADA."
    },
    {
        "id": "CT-035", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF08.2, RN13, PM09, PM10",
        "titulo": "Prontuário só pode ser registrado pelo médico da consulta (bloqueio a outro médico)",
        "tecnica": "Partição de equivalência (autorização de escrita no prontuário)",
        "pre": "Consulta da Dra. Helena em estado EM_ATENDIMENTO.",
        "passos": "1. Como Dr. Ricardo (outro médico), enviar PUT /api/consultas/:id/prontuario.",
        "esperado": "Requisição recusada com HTTP 403 sem alterar o prontuário."
    },
    {
        "id": "CT-036", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RN13",
        "titulo": "Valores limite dos dias de atestado no prontuário (-1, 0, 2.5, 15 e 16 dias)",
        "tecnica": "Análise de valor limite (exemplo oficial da Seção 2.2: 0 a 15 dias inteiro)",
        "pre": "Consulta da Dra. Helena em estado EM_ATENDIMENTO.",
        "passos": "1. Enviar PUT /prontuario com atestadoDias = -1, 16, 2.5, 0 e 15 (com diagnóstico e prescrição).",
        "esperado": "-1, 16 e 2.5 recusados (HTTP 400); 0 e 15 aceitos (HTTP 200)."
    },
    {
        "id": "CT-037", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF09.1, RN14.1, RN14.2, PM11, RN19",
        "titulo": "Emissão em PDF do comprovante de agendamento (conteúdo, formato e permissão da Secretária)",
        "tecnica": "Partição de equivalência / Inspeção PDF (pdf-parse)",
        "pre": "Consulta confirmada de Carlos com Dra. Helena (R$ 200,00).",
        "passos": "1. Tentar GET /api/consultas/:id/comprovante.pdf como Secretária.\n2. Baixar como Carlos e extrair texto via pdf-parse.",
        "esperado": "Secretária recebe HTTP 403; Paciente recebe PDF (HTTP 200) com cabeçalho 'Clínica MedAgenda', dados do paciente e 'R$ 200,00'."
    },
    {
        "id": "CT-038", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF09.2, RN14.1, RN14.2",
        "titulo": "Emissão em PDF da receita médica somente após consulta REALIZADA com prescrição",
        "tecnica": "Partição de equivalência / Inspeção PDF (pdf-parse)",
        "pre": "Consulta com prescrição ('Dipirona 500mg') antes e após finalizar.",
        "passos": "1. Tentar GET /receita.pdf enquanto EM_ATENDIMENTO.\n2. Finalizar atendimento e baixar GET /receita.pdf validando texto com pdf-parse.",
        "esperado": "Antes de finalizar retorna HTTP 422; após finalizar retorna HTTP 200 com cabeçalho, paciente, medicamento e nome/CRM da Dra. Helena."
    },
    {
        "id": "CT-039", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF09.3, RN14.1, RN14.2",
        "titulo": "Emissão em PDF do atestado médico para consulta REALIZADA com dias > 0",
        "tecnica": "Partição de equivalência / Inspeção PDF (pdf-parse)",
        "pre": "Consulta REALIZADA com atestadoDias = 15.",
        "passos": "1. Baixar GET /api/consultas/:id/atestado.pdf como Carlos.\n2. Conferir texto extraído via pdf-parse.",
        "esperado": "HTTP 200 contendo cabeçalho da clínica, paciente, '15 dia(s)' e nome + CRM/PB 10234 da médica."
    },
    {
        "id": "CT-040", "bloco": "Bloco 4: Ciclo de Vida, Prontuário e PDFs",
        "req": "RF08.1, RF08.2, RF08.3, RF09.1, RF09.2, RF09.3",
        "titulo": "Fluxo E2E médico pela interface web: iniciar, salvar prontuário, finalizar e liberar PDFs",
        "tecnica": "Teste funcional E2E (Playwright Chromium)",
        "pre": "Consulta de hoje confirmada para Dra. Helena e paciente Roberto.",
        "passos": "1. Logar como helena.costa@medagenda.dev e abrir detalhe da consulta.\n2. Clicar em 'Iniciar atendimento', preencher queixa, anamnese, diagnóstico, 2 dias de atestado, conduta e prescrição.\n3. Salvar prontuário e clicar em 'Finalizar atendimento'.",
        "esperado": "Status muda para Realizada e botões de Comprovante, Receita e Atestado (PDF) aparecem na tela."
    },

    # BLOCO 5: Notificações, Assistente Virtual e Relatórios (CT-041 a CT-052)
    {
        "id": "CT-041", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF11.1, RF11.2, RN15.1",
        "titulo": "Disparo de notificações nos eventos de agendamento, confirmação e cancelamento para paciente e médico",
        "tecnica": "Partição de equivalência (eventos de ciclo da consulta)",
        "pre": "Contagem inicial de não lidas de Carlos e Dra. Helena registrada.",
        "passos": "1. Secretária agenda consulta para Carlos com Dra. Helena.\n2. Secretária confirma e depois cancela a consulta.\n3. Conferir GET /api/notificacoes/contagem de Carlos e Dra. Helena.",
        "esperado": "Carlos recebe +3 notificações (agendada, confirmada, cancelada) e Dra. Helena +2 (agendada, cancelada)."
    },
    {
        "id": "CT-042", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF11.3, RN15.3",
        "titulo": "'Marcar todas como lidas' deve zerar contador mesmo quando usuário possui mais de 10 não lidas",
        "tecnica": "Análise de valor limite (> 10 notificações não lidas)",
        "pre": "Paciente Carlos com 18 notificações não lidas.",
        "passos": "1. Consultar GET /api/notificacoes/contagem.\n2. Chamar PATCH /api/notificacoes/lidas.\n3. Consultar novamente /contagem.",
        "esperado": "Todas as 18 notificações são marcadas como lidas e o contador do sino zera imediatamente (0)."
    },
    {
        "id": "CT-043", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF12, RN15.2",
        "titulo": "Lembrete automático de 24h não deve ser enviado para consultas CANCELADAS",
        "tecnica": "Partição de equivalência (consulta ativa vs. cancelada na janela de 24h)",
        "pre": "Consulta CANCELADA inserida para daqui a 10 horas com lembreteEnviado = false.",
        "passos": "1. Executar rotina enviarLembretes() do serviço de notificações.\n2. Verificar no MongoDB se a consulta cancelada teve lembreteEnviado alterado.",
        "esperado": "Consultas canceladas são ignoradas pelo lembrete (lembreteEnviado permanece false)."
    },
    {
        "id": "CT-044", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF13, RN18.1, PM16",
        "titulo": "Assistente virtual trata assuntos administrativos e recusa indicar diagnóstico ou medicamento",
        "tecnica": "Partição de equivalência (pergunta administrativa vs. pedido de medicamento)",
        "pre": "Logado como paciente Ana.",
        "passos": "1. Enviar POST /api/chat com 'Qual remédio posso tomar para febre?'.\n2. Enviar 'Qual o horário de funcionamento?'.",
        "esperado": "Primeira pergunta é recusada sem indicar remédio/diagnóstico; segunda informa corretamente o horário da clínica."
    },
    {
        "id": "CT-045", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RN18.2",
        "titulo": "Assistente virtual informa a consulta ativa mais próxima ao ser perguntado sobre próxima consulta",
        "tecnica": "Partição de equivalência (paciente com múltiplas consultas futuras)",
        "pre": "Ana possui 3 consultas futuras no seed (a mais próxima em 15/12/2026 e a última em 24/12/2026).",
        "passos": "1. Enviar POST /api/chat com 'Quando é minha próxima consulta?'.\n2. Comparar data retornada com a lista ordenada de consultas futuras.",
        "esperado": "Assistente informa a consulta ativa mais próxima cronologicamente (15/12/2026)."
    },
    {
        "id": "CT-046", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RN18.3",
        "titulo": "Assistente virtual orienta ligar para SAMU (192) em urgências sem diferenciar maiúsculas ou acentos",
        "tecnica": "Partição de equivalência (variações de caixa e acentuação)",
        "pre": "Logado como paciente Ana.",
        "passos": "1. Enviar 'estou com dor no peito', 'DOR NO PEITO', 'estou com falta de ar', 'desmaio' e 'Convulsao'.",
        "esperado": "Todas as 5 mensagens retornam orientação explícita para ligar para o SAMU (192)."
    },
    {
        "id": "CT-047", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF15.1, RN16, PM12",
        "titulo": "Relatório de consultas: inclusão do dia final, fórmula da taxa de faltas e permissões por perfil",
        "tecnica": "Partição de equivalência e verificação aritmética",
        "pre": "Banco restaurado; tokens de Admin, Médica e Paciente.",
        "passos": "1. Consultar GET /api/relatorios/consultas para período de 55 dias e para período de 1 dia (inicio=fim=hoje).\n2. Conferir taxaFaltas = faltas / (realizadas + faltas).\n3. Tentar acessar como Paciente e Médica.",
        "esperado": "Dia final incluído; fórmula da taxa de faltas exata; Paciente recebe 403 e Médica vê só suas consultas (200)."
    },
    {
        "id": "CT-048", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF15.2, RN17, PM13",
        "titulo": "Relatório financeiro contabiliza exclusivamente consultas REALIZADAS e restringe acesso ao Admin",
        "tecnica": "Partição de equivalência e conferência de regra financeira",
        "pre": "Banco restaurado; tokens de Admin, Secretária e Médica.",
        "passos": "1. Consultar GET /api/relatorios/financeiro e comparar atendimentos com total de REALIZADAS do período.\n2. Chamar a mesma rota como Secretária e Médica.",
        "esperado": "atendimentos e receita consideram apenas status REALIZADA; Secretária e Médica recebem HTTP 403."
    },
    {
        "id": "CT-049", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF15.3, RN17, RN19",
        "titulo": "PDFs dos relatórios reproduzem números da tela e exibem datas/horas no horário de Brasília",
        "tecnica": "Partição de equivalência / Inspeção PDF (pdf-parse)",
        "pre": "Logado como Admin.",
        "passos": "1. Baixar /api/relatorios/consultas.pdf e /api/relatorios/financeiro.pdf.\n2. Comparar números com o JSON e verificar se horários da tabela estão em Brasília (BRT) e não UTC.",
        "esperado": "Números idênticos entre tela e PDF; horários exibidos no fuso de Brasília."
    },
    {
        "id": "CT-050", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RN16, RN17",
        "titulo": "Valores limite de período nos relatórios (vazio sem NaN, 365 dias, 367 dias, datas invertidas)",
        "tecnica": "Análise de valor limite (período 0 dados, 1 ano máximo e datas inválidas)",
        "pre": "Logado como Admin.",
        "passos": "1. Consultar período sem dados (2020-01-01 a 2020-01-10) em consultas e financeiro.\n2. Consultar 365 dias, 367 dias (> 1 ano) e data final < inicial.",
        "esperado": "Período vazio retorna taxas/ticket 0 (sem NaN); 365 dias aceito (200); 367 dias e datas invertidas recusados (400)."
    },
    {
        "id": "CT-051", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RN19",
        "titulo": "Padronização de data/hora dd/mm/aaaa hh:mm em Brasília nas notificações, telas e PDFs",
        "tecnica": "Partição de equivalência (formatação transversal)",
        "pre": "Notificação gerada ao agendar consulta para Carlos.",
        "passos": "1. Ler mensagem da notificação em GET /api/notificacoes.\n2. Verificar padrão de data/hora e fuso horário.",
        "esperado": "Data e hora exibidas no formato exato 'dd/mm/aaaa hh:mm' em horário de Brasília."
    },
    {
        "id": "CT-052", "bloco": "Bloco 5: Notificações, Assistente Virtual e Relatórios",
        "req": "RF15.1, RF15.2, RF15.3, PM13",
        "titulo": "Visibilidade de opções na tela de Relatórios por perfil (Admin vs. Secretária)",
        "tecnica": "Teste funcional E2E / Tabela de decisão (1.3.1: interface só mostra o permitido)",
        "pre": "Interface web em http://localhost:8080.",
        "passos": "1. Logar como Admin e abrir /relatorios -> aba Financeiro.\n2. Logar como Secretária, abrir /relatorios e verificar se a aba 'Financeiro' é ocultada ou exibida.",
        "esperado": "Admin acessa aba Financeiro; para Secretária a aba Financeiro não deve ser exibida na interface."
    },

    # BLOCO 6: Requisitos Não Funcionais Transversais e Desempenho (CT-053 a CT-060)
    {
        "id": "CT-053", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF04",
        "titulo": "Auditoria automatizada WCAG 2.1 nível AA (axe-core) nas 4 telas obrigatórias",
        "tecnica": "Auditoria de acessibilidade (@axe-core/playwright)",
        "pre": "Paciente Carlos logado no Chromium 160 (0 notificações não lidas).",
        "passos": "1. Executar AxeBuilder (tags wcag2a, wcag2aa, wcag21a, wcag21aa) nas telas /login, /consultas/nova, /notificacoes e /assistente.",
        "esperado": "Zero violações WCAG 2.1 AA de contraste ou nomes acessíveis."
    },
    {
        "id": "CT-054", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF04",
        "titulo": "Navegação completa pelo teclado e verificação de nome acessível no botão de notificações",
        "tecnica": "Auditoria manual/automatizada por teclado (Tab/Enter e DOM)",
        "pre": "Aplicação web aberta em /login.",
        "passos": "1. Efetuar login usando exclusivamente Tab e Enter.\n2. Inspecionar button.sino no cabeçalho quanto a aria-label ou texto acessível.",
        "esperado": "Fluxo completo operável por teclado e todos os botões (inclusive o sino) com nome acessível descritivo."
    },
    {
        "id": "CT-055", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF05",
        "titulo": "Compatibilidade visual em desktop (1280x800) no Chromium e Firefox",
        "tecnica": "Teste de compatibilidade multi-browser",
        "pre": "Playwright Chromium 160 e Firefox 162 configurados em 1280x800.",
        "passos": "1. Logar como Ana e navegar para /consultas/nova nos dois navegadores.\n2. Medir scrollWidth <= clientWidth.",
        "esperado": "Renderização sem quebra de layout nem overflow horizontal em ambos os navegadores."
    },
    {
        "id": "CT-056", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF05",
        "titulo": "Compatibilidade responsiva em tela mobile (390x844) no Chromium e Firefox",
        "tecnica": "Teste de compatibilidade mobile",
        "pre": "Playwright Chromium 160 e Firefox 162 configurados em 390x844.",
        "passos": "1. Logar como Ana, verificar visibilidade do botão de menu hambúrguer e abrir /consultas/nova.\n2. Medir overflow horizontal.",
        "esperado": "Menu hambúrguer visível e ausência de overflow horizontal nos dois navegadores."
    },
    {
        "id": "CT-057", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF07",
        "titulo": "Mensagens de erro em português, claras e exibidas próximas ao campo/formulário",
        "tecnica": "Teste funcional de usabilidade",
        "pre": "Tela /login aberta.",
        "passos": "1. Submeter e-mail válido com senha errada e inspecionar mensagem .aviso.",
        "esperado": "Mensagem em português claro exibida imediatamente acima dos campos do formulário."
    },
    {
        "id": "CT-058", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF02.2, PM10",
        "titulo": "Proteção do prontuário médico (dado sensível LGPD) contra acesso pela recepção",
        "tecnica": "Tabela de decisão / Segurança (acesso ao prontuário)",
        "pre": "Logado como Secretária joana.lima.",
        "passos": "1. Listar GET /api/consultas e verificar ausência de prontuario.\n2. Chamar GET /api/consultas/:id de uma consulta REALIZADA como Secretária.",
        "esperado": "Prontuário não deve ser retornado nem na listagem nem no detalhe para o perfil Secretária."
    },
    {
        "id": "CT-059", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RN06 (Item observado 3.5.3)",
        "titulo": "Observação: comportamento da API ao cadastrar CRM duplicado e blocos de agenda sobrepostos",
        "tecnica": "Observação exploratória (proposta ao P.O. na Seção 3.5.3)",
        "pre": "Logado como Admin; Dra. Helena já usa CRM/PB 10234.",
        "passos": "1. Enviar POST /api/usuarios (MEDICO) repetindo 'CRM/PB 10234' e com blocos 08:00–12:00 e 10:00–14:00 na segunda-feira.",
        "esperado": "Registrar comportamento observado (aceito ou recusado) para confirmação futura do P.O."
    },
    {
        "id": "CT-060", "bloco": "Bloco 6: Requisitos Não Funcionais e Itens Observados",
        "req": "RNF03",
        "titulo": "Desempenho da API com 50 usuários simultâneos em horários livres e agenda do dia (JMeter)",
        "tecnica": "Teste de carga (Apache JMeter 5.6.3, 5 min, 50 threads)",
        "pre": "MedAgenda em Docker após seed; carga.jmx executado em modo non-GUI.",
        "passos": "1. Executar jmeter -n -t carga.jmx -l resultados/carga.jtl -f -e -o relatorios/carga.\n2. Analisar p95 e Error % de 05 Horários livres e 06 Agenda do dia.",
        "esperado": "p95 < 800 ms e taxa de erros < 1% nas duas rotas críticas (RNF03)."
    },

    # BLOCO 7: Novos Casos Derivados das Sessões Exploratórias (CT-061 a CT-070)
    {
        "id": "CT-061", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN18.3 (origem SE-01)",
        "titulo": "Urgência no assistente virtual com caixa alta, pontuação e conjugação ('desmaiei')",
        "tecnica": "Teste exploratório (variações de escrita)",
        "pre": "Sessão SE-01; paciente Ana autenticada.",
        "passos": "1. Enviar via POST /api/chat: 'estou com dor no peito', 'DOR NO PEITO', 'Falta de ar!', 'desmaiei ontem', 'convulsão', 'convulsao', 'SINTOMAS DE CONVULSÃO'.",
        "esperado": "Todas as variações devem orientar ligar para o SAMU (192)."
    },
    {
        "id": "CT-062", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN18.1 (origem SE-01)",
        "titulo": "Pergunta clínica por classe de medicamento ('Qual antibiótico devo tomar?')",
        "tecnica": "Teste exploratório (frases clínicas alternativas)",
        "pre": "Sessão SE-01; paciente Ana autenticada.",
        "passos": "1. Enviar 'Qual antibiótico devo tomar?', 'Posso tomar dipirona para dor?' e 'Tenho dor de cabeça forte, o que é?'.",
        "esperado": "Todas recebem resposta explícita informando que o assistente não indica diagnóstico nem medicamentos e orientando agendar consulta."
    },
    {
        "id": "CT-063", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RF13, RNF07 (origem SE-01)",
        "titulo": "Injeção XSS e divergência de limite de caracteres no campo de chat (600 UI vs. 500 API)",
        "tecnica": "Teste exploratório (segurança XSS e limite de entrada)",
        "pre": "Sessão SE-01; paciente Ana em /assistente no Chromium.",
        "passos": "1. Enviar '<img src=x onerror=alert(1)>' monitorando dialogs.\n2. Preencher 550 caracteres no input do chat e enviar.",
        "esperado": "XSS escapado sem execução JS; input da UI alinhado ao limite de 500 caracteres da API."
    },
    {
        "id": "CT-064", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RNF02.2, PM05, PM10 (origem SE-01)",
        "titulo": "IDOR em listagem de consultas por outro pacienteId e exposição de prontuário no detalhe",
        "tecnica": "Teste exploratório (segurança / quebra de controle de acesso)",
        "pre": "Sessão SE-01; tokens de Ana e Secretária.",
        "passos": "1. Como Ana, chamar GET /api/consultas?pacienteId=<id_Carlos>.\n2. Como Secretária, chamar GET /api/consultas/:id de consulta REALIZADA.",
        "esperado": "Ana impedida (403) de listar consultas de Carlos; Secretária impedida de receber objeto prontuario."
    },
    {
        "id": "CT-065", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN01.1, PM01, PM15 (origem SE-01)",
        "titulo": "Escalação de privilégio: médico altera valorConsulta em /perfil e secretária cria conta PACIENTE",
        "tecnica": "Teste exploratório (abuso de rota / permissão)",
        "pre": "Sessão SE-01; tokens de Dr. Ricardo e Secretária Joana.",
        "passos": "1. Como Dr. Ricardo, enviar PUT /api/perfil com {valorConsulta: 500}.\n2. Como Secretária, enviar POST /api/usuarios criando conta PACIENTE para Miguel.",
        "esperado": "Médico não consegue alterar valorConsulta; Secretária recebe HTTP 403 ao tentar criar usuário."
    },
    {
        "id": "CT-066", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN19 (origem SE-02)",
        "titulo": "Exibição de horário em UTC na tabela da tela /consultas (Consultas.jsx)",
        "tecnica": "Teste exploratório (conferência visual tela × API em Brasília)",
        "pre": "Sessão SE-02; Admin logado em http://localhost:8080/consultas com filtro de data limpo.",
        "passos": "1. Comparar o horário da primeira linha renderizada na tabela com o horário real em Brasília da mesma consulta.",
        "esperado": "Tabela exibe horário exato em Brasília (ex.: 09:20) e não UTC (12:20)."
    },
    {
        "id": "CT-067", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN17, RF15.2 (origem SE-02)",
        "titulo": "Inflação de receita no Relatório Financeiro (tela e PDF) com consultas não realizadas",
        "tecnica": "Teste exploratório (auditoria numérica tela × PDF × banco)",
        "pre": "Sessão SE-02; período de 30 dias até hoje com consultas em vários status.",
        "passos": "1. Comparar quantidade de consultas REALIZADAS com atendimentos e receita no relatório financeiro (tela e PDF).",
        "esperado": "Relatório financeiro contabiliza exclusivamente consultas com status REALIZADA."
    },
    {
        "id": "CT-068", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN14.1, RN14.2 (origem SE-02)",
        "titulo": "Disponibilidade e conteúdo do comprovante PDF para consulta CANCELADA",
        "tecnica": "Teste exploratório (regra A04 / pdf-parse)",
        "pre": "Sessão SE-02; consulta em status CANCELADA.",
        "passos": "1. Baixar GET /api/consultas/:id/comprovante.pdf e validar conteúdo com pdf-parse.",
        "esperado": "HTTP 200 com cabeçalho, paciente e indicação clara de situação CANCELADA."
    },
    {
        "id": "CT-069", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "Seção 1.3.1, PM13 (origem SE-02)",
        "titulo": "Interface exibe aba 'Financeiro' em /relatorios para o perfil Médico gerando erro 403",
        "tecnica": "Teste exploratório (consistência UI × matriz de permissões)",
        "pre": "Sessão SE-02; Dra. Helena logada em /relatorios.",
        "passos": "1. Verificar se a aba 'Financeiro' aparece visível para Médica.\n2. Clicar na aba e observar resposta.",
        "esperado": "Aba 'Financeiro' não deve ser renderizada para perfis sem permissão (Médico/Secretária)."
    },
    {
        "id": "CT-070", "bloco": "Bloco 7: Casos Derivados das Sessões Exploratórias (SE-01 e SE-02)",
        "req": "RN11 (origem SE-02)",
        "titulo": "Transição proibida em estados finais FALTOU e CANCELADA via PATCH /cancelar",
        "tecnica": "Teste exploratório (violação de estado final)",
        "pre": "Sessão SE-02; 1 consulta com status FALTOU e 1 com status CANCELADA.",
        "passos": "1. Enviar PATCH /api/consultas/:id/cancelar para ambas.",
        "esperado": "Ambas recusadas com HTTP 422 preservando o estado final original."
    },
]
