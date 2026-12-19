// The Portuguese UI text is the source key. Meeting content is never translated here.
(() => {
  "use strict";
  const rows = [
  [
    "MinuteTrace | Caderno de reuniões",
    "MinuteTrace | Meeting notebook",
    "MinuteTrace | Cuaderno de reuniones"
  ],
  [
    "Pular para o conteúdo",
    "Skip to content",
    "Saltar al contenido"
  ],
  [
    "＋ Nova reunião",
    "＋ New meeting",
    "＋ Nueva reunión"
  ],
  [
    "+ Nova reunião",
    "+ New meeting",
    "+ Nueva reunión"
  ],
  [
    "Seu caderno",
    "Your notebook",
    "Tu cuaderno"
  ],
  [
    "Arquivo local",
    "Local archive",
    "Archivo local"
  ],
  [
    "MEU ESPAÇO / REUNIÕES",
    "MY SPACE / MEETINGS",
    "MI ESPACIO / REUNIONES"
  ],
  [
    "Sem nuvem",
    "No cloud",
    "Sin nube"
  ],
  [
    "Caderno de atas · 01",
    "Meeting notebook · 01",
    "Cuaderno de actas · 01"
  ],
  [
    "Da conversa",
    "From conversation",
    "De la conversación"
  ],
  [
    "ao combinado",
    "to decisions",
    "a los acuerdos"
  ],
  [
    "Guarde as decisões e volte à fala que deu origem a cada uma.",
    "Keep track of decisions and go back to the words behind each one.",
    "Guarda las decisiones y vuelve a las palabras que dieron pie a cada una."
  ],
  [
    "Importar reunião",
    "Import meeting",
    "Importar reunión"
  ],
  [
    "Nome da reunião",
    "Meeting title",
    "Título de la reunión"
  ],
  [
    "Ex.: Assembleia da biblioteca",
    "E.g. Library committee meeting",
    "P. ej.: Asamblea de la biblioteca"
  ],
  [
    "Áudio da conversa",
    "Meeting audio",
    "Audio de la reunión"
  ],
  [
    "WAV PCM de 16 bits, até 30 minutos e 150 MiB.",
    "16-bit PCM WAV, up to 30 minutes and 150 MiB.",
    "WAV PCM de 16 bits, hasta 30 minutos y 150 MiB."
  ],
  [
    "Tenho autorização para usar este áudio.",
    "I have permission to use this audio.",
    "Tengo autorización para usar este audio."
  ],
  [
    "Transcrever neste computador",
    "Transcribe on this computer",
    "Transcribir en este equipo"
  ],
  [
    "Sem bot na chamada. Sem microfone ligado. Somente o arquivo que você escolher.",
    "No meeting bot. No microphone access. Only the file you choose.",
    "Sin bot en la llamada. Sin acceso al micrófono. Solo el archivo que elijas."
  ],
  [
    "Caderno de atas / reunião",
    "Meeting notebook / meeting",
    "Cuaderno de actas / reunión"
  ],
  [
    "Tentar novamente",
    "Try again",
    "Volver a intentar"
  ],
  [
    "Apagar reunião",
    "Delete meeting",
    "Eliminar reunión"
  ],
  [
    "Transcrição",
    "Transcript",
    "Transcripción"
  ],
  [
    "Escolha uma fala para ouvir somente aquele trecho.",
    "Choose a transcript segment to hear just that part.",
    "Elige un fragmento de la transcripción para escuchar solo esa parte."
  ],
  [
    "Buscar na transcrição",
    "Search transcript",
    "Buscar en la transcripción"
  ],
  [
    "Palavra ou trecho…",
    "Word or phrase…",
    "Palabra o frase…"
  ],
  [
    "Palavra ou trecho.",
    "Word or phrase.",
    "Palabra o frase."
  ],
  [
    "Ata",
    "Minutes",
    "Acta"
  ],
  [
    "Revisão humana",
    "Human review",
    "Revisión humana"
  ],
  [
    "Exportar ata com fontes",
    "Export minutes with sources",
    "Exportar acta con fuentes"
  ],
  [
    "Exportar ata",
    "Export minutes",
    "Exportar acta"
  ],
  [
    "Incluir trechos de áudio no ZIP",
    "Include audio clips in the ZIP",
    "Incluir fragmentos de audio en el ZIP"
  ],
  [
    "Incluir trechos de áudio",
    "Include audio clips",
    "Incluir fragmentos de audio"
  ],
  [
    "Por padrão, a exportação contém só o texto. Inclua áudio apenas se puder compartilhá-lo.",
    "The export contains text only by default. Include audio only if you have permission to share it.",
    "La exportación solo incluye texto por defecto. Incluye el audio únicamente si tienes permiso para compartirlo."
  ],
  [
    "ZIP com a ata em Markdown e os trechos citados. Ao compartilhar, esses áudios também serão enviados.",
    "ZIP containing the Markdown minutes and cited clips. Sharing it will also share the audio.",
    "ZIP con el acta en Markdown y los fragmentos citados. Al compartirlo, también compartirás el audio."
  ],
  [
    "Conferir a fonte",
    "Check the source",
    "Comprobar la fuente"
  ],
  [
    "O player começa em zero porque contém apenas a fala selecionada.",
    "Playback starts at zero because the player contains only the selected clip.",
    "La reproducción empieza en cero porque el reproductor contiene solo el fragmento seleccionado."
  ],
  [
    "Texto deste trecho",
    "Text of this segment",
    "Texto de este fragmento"
  ],
  [
    "Ver transcrição original",
    "View original transcript",
    "Ver la transcripción original"
  ],
  [
    "Salvar correção",
    "Save correction",
    "Guardar corrección"
  ],
  [
    "O que ficou decidido?",
    "What was decided?",
    "¿Qué se decidió?"
  ],
  [
    "Registre só o que a fala sustenta.",
    "Record only what the clip supports.",
    "Anota solo lo que respalda el fragmento."
  ],
  [
    "Ouvi este trecho e conferi que sustenta a decisão.",
    "I listened to this clip and verified that it supports the decision.",
    "Escuché este fragmento y comprobé que respalda la decisión."
  ],
  [
    "Adicionar decisão à ata",
    "Add decision to minutes",
    "Añadir decisión al acta"
  ],
  [
    "Idioma da interface",
    "Interface language",
    "Idioma de la interfaz"
  ],
  [
    "Idioma do áudio",
    "Spoken language",
    "Idioma del audio"
  ],
  [
    "Detectar automaticamente",
    "Detect automatically",
    "Detectar automáticamente"
  ],
  [
    "Idioma da ata",
    "Minutes language",
    "Idioma del acta"
  ],
  [
    "Idioma detectado",
    "Detected language",
    "Idioma detectado"
  ],
  [
    "Importando…",
    "Importing…",
    "Importando…"
  ],
  [
    "Transcrevendo neste computador…",
    "Transcribing on this computer…",
    "Transcribiendo en este equipo…"
  ],
  [
    "Transcrição concluída. Confira as falas antes de registrar decisões.",
    "Transcription complete. Review the clips before recording decisions.",
    "Transcripción completada. Revisa los fragmentos antes de registrar decisiones."
  ],
  [
    "Não há reuniões neste caderno.",
    "This notebook has no meetings yet.",
    "Todavía no hay reuniones en este cuaderno."
  ],
  [
    "Sem resultados para esta busca.",
    "No results for this search.",
    "No hay resultados para esta búsqueda."
  ],
  [
    "Nenhuma decisão confirmada.",
    "No confirmed decisions yet.",
    "Todavía no hay decisiones confirmadas."
  ],
  [
    "trechos",
    "segments",
    "fragmentos"
  ],
  [
    "Fonte",
    "Source",
    "Fuente"
  ],
  [
    "Correção salva.",
    "Correction saved.",
    "Corrección guardada."
  ],
  [
    "Decisão adicionada.",
    "Decision added.",
    "Decisión añadida."
  ],
  [
    "Confira o áudio e marque a confirmação.",
    "Check the audio and tick the confirmation box.",
    "Comprueba el audio y marca la casilla de confirmación."
  ],
  [
    "Apagar definitivamente esta reunião e seu áudio local?",
    "Permanently delete this meeting and its local audio?",
    "¿Eliminar permanentemente esta reunión y su audio local?"
  ],
  [
    "Reunião apagada.",
    "Meeting deleted.",
    "Reunión eliminada."
  ],
  [
    "Falha ao abrir o áudio.",
    "Couldn't open the audio.",
    "No se pudo abrir el audio."
  ],
  [
    "Sem conexão com o aplicativo local.",
    "Couldn't connect to the local app.",
    "No se pudo conectar con la aplicación local."
  ],
  [
    "Selecione um trecho.",
    "Select a segment.",
    "Selecciona un fragmento."
  ],
  [
    "Salve ou descarte sua correção antes de confirmar uma decisão.",
    "Save or discard your correction before confirming a decision.",
    "Guarda o descarta la corrección antes de confirmar una decisión."
  ],
  [
    "O áudio não será traduzido.",
    "The audio will not be translated.",
    "El audio no se traducirá."
  ],
  [
    "Biblioteca",
    "Library",
    "Biblioteca"
  ],
  [
    "abrir fonte",
    "open source clip",
    "abrir fragmento de origen"
  ],
  [
    "Selecione um áudio.",
    "Select an audio file.",
    "Selecciona un archivo de audio."
  ],
  [
    "Ouça o trecho até o fim antes de confirmar.",
    "Listen to the full clip before confirming.",
    "Escucha el fragmento completo antes de confirmar."
  ],
  [
    "Ata exportada.",
    "Minutes exported.",
    "Acta exportada."
  ],
  [
    "Idioma não disponível.",
    "Language unavailable.",
    "Idioma no disponible."
  ],
  [
    "Nenhum áudio é enviado.",
    "No audio is uploaded.",
    "No se sube ningún audio."
  ],
  [
    "Processamento local",
    "Local processing",
    "Procesamiento local"
  ],
  [
    "O áudio original não foi alterado.",
    "The original audio was not modified.",
    "El audio original no se ha modificado."
  ],
  [
    "Tamanho do arquivo ou da mensagem fora do limite.",
    "File or message exceeds the size limit.",
    "El archivo o el mensaje supera el límite de tamaño."
  ],
  [
    "Formato de dados inválido.",
    "Invalid data format.",
    "Formato de datos no válido."
  ],
  [
    "Confirme a autorização antes de importar.",
    "Confirm permission before importing.",
    "Confirma la autorización antes de importar."
  ],
  [
    "Arquivo vazio.",
    "Empty file.",
    "Archivo vacío."
  ],
  [
    "Envio interrompido.",
    "Transfer interrupted.",
    "Transferencia interrumpida."
  ],
  [
    "Campo vazio ou longo demais.",
    "Field is empty or too long.",
    "El campo está vacío o es demasiado largo."
  ],
  [
    "Use WAV PCM de 16 bits, mono ou estéreo (8 a 96 kHz).",
    "Use 16-bit PCM WAV, mono or stereo (8–96 kHz).",
    "Usa WAV PCM de 16 bits, mono o estéreo (8 a 96 kHz)."
  ],
  [
    "O áudio precisa ter entre um instante e 30 minutos.",
    "Audio must be longer than zero seconds and at most 30 minutes.",
    "El audio debe durar más de cero segundos y no superar los 30 minutos."
  ],
  [
    "O WAV está incompleto.",
    "The WAV file is incomplete.",
    "El archivo WAV está incompleto."
  ],
  [
    "Arquivo inválido. Importe um WAV PCM de 16 bits.",
    "Invalid file. Import a 16-bit PCM WAV file.",
    "Archivo no válido. Importa un WAV PCM de 16 bits."
  ],
  [
    "Trecho sem duração.",
    "Clip has no duration.",
    "El fragmento no tiene duración."
  ],
  [
    "Saída desconhecida do motor de transcrição.",
    "Unknown output from the transcription engine.",
    "Salida desconocida del motor de transcripción."
  ],
  [
    "Motor ou modelo local ausente. Nenhum áudio foi enviado.",
    "The local engine or model is missing. No audio was uploaded.",
    "Falta el motor o el modelo local. No se subió ningún audio."
  ],
  [
    "O motor local não conseguiu interpretar este WAV.",
    "The local engine couldn't read this WAV file.",
    "El motor local no pudo leer este archivo WAV."
  ],
  [
    "Ouça e confira a fonte antes de confirmar.",
    "Listen and check the source before confirming.",
    "Escucha y comprueba la fuente antes de confirmar."
  ],
  [
    "Aguarde o processamento para apagar.",
    "Wait for processing to finish before deleting.",
    "Espera a que termine el procesamiento para eliminar."
  ],
  [
    "A transcrição não está em estado de falha.",
    "The transcription isn't in a failed state.",
    "La transcripción no está en estado de error."
  ],
  [
    "Aguarde a transcrição antes de exportar.",
    "Wait for transcription to finish before exporting.",
    "Espera a que termine la transcripción antes de exportar."
  ],
  [
    "Ação não permitida.",
    "Action not allowed.",
    "Acción no permitida."
  ],
  [
    "Não encontrado.",
    "Not found.",
    "No se encontró."
  ],
  [
    "Erro interno.",
    "Internal error.",
    "Error interno."
  ]
];
  window.MINUTE_TRACE_I18N = Object.freeze(Object.fromEntries(
    ["pt-BR", "en", "es"].map((locale, i) => [locale, Object.freeze(Object.fromEntries(
      rows.map(row => [row[0], row[i]])
    ))])
  ));
})();
