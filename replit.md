# Projeto Portal CPF

## Visão Geral
Projeto em Python/Flask com HTML para consulta de dados via CPF. O usuário acessa com o CPF na URL e visualiza uma tela informativa de "Canal Oficial" antes de ver os dados.

## Estrutura do Projeto
```
├── app.py              # Aplicação Flask principal
├── templates/
│   ├── index.html      # Tela principal com popup informativo
│   └── sem_cpf.html    # Tela de erro quando não há CPF
├── static/             # Arquivos estáticos (CSS, JS, imagens)
└── attached_assets/    # Assets anexados
```

## Como Funciona
1. Usuário acessa `/<cpf>` (ex: `/01234567890`)
2. Tela de popup informativo é exibida
3. Ao clicar no botão, popup fecha e dados são carregados via API
4. API externa: `https://searchapi.dnnl.live/consulta?token_api=6413&cpf=XXX`

## Tecnologias
- Python 3.11
- Flask (backend)
- HTML/CSS com Tailwind CSS (frontend)
- Font Awesome (ícones)
- Montserrat (fonte)

## Preferências do Usuário
- Projeto em Python e HTML (sem TypeScript)
- Estilo visual baseado no layout fornecido
- CPF via URL

## Mudanças Recentes
- 13/01/2026: Alteração do popup de carregamento para mostrar captura de pagamento da primeira taxa (R$147,94):
  - Removida logo gov.br, mantida apenas Receita Federal
  - Texto alterado para "Captura de pagamento identificada na base fiscal e-CAC Receita Federal Brasil"
  - Adicionado container de valor tributário (R$147,94) durante carregamento
  - Adicionado brasão da República Federativa ao confirmar captura
  - Mantido tempo de carregamento original
- 06/01/2026: Criação inicial do projeto com tela de popup informativa
