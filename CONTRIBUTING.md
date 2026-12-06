# Contribuindo com o Lemos OS Survival Edition

Contribuições da comunidade são muito bem-vindas! Este projeto segue **5 princípios inegociáveis**:

1. **100% Offline por padrão:** nenhuma página pode depender de CDN externa, Google Fonts ou API na nuvem para funcionar.
2. **Leveza extrema:** tudo deve rodar com folga em um **Raspberry Pi 3B (1 GB RAM)** sem exigir Docker pesado ou bancos de dados complexos.
3. **Longevidade do cartão microSD:** evite escritas periódicas desnecessárias; use escritas atômicas (`tmp` + `os.replace`) e logs limitados.
4. **Alto contraste e usabilidade sob estresse:** botões grandes em telas de emergência, compatibilidade com **Modo Visão Noturna** e mobile-first.
5. **Privacidade:** nunca inclua senhas reais, endereços residenciais, IPs pessoais ou dados familiares em Pull Requests.

## Ideias para Contribuir
- Tradução do portal e manuais para inglês e espanhol (i18n).
- Integração opcional com **Meshtastic / LoRa** via USB serial para mensagens a longa distância.
- Novos manuais de campo revisados (ex.: purificação avançada, preservação de alimentos, veterinária básica).
- Suporte a recepção de imagens meteorológicas NOAA/Meteor via RTL-SDR.
- Perfis prontos de download de mapas PMTiles para outros países da América Latina e Europa.
