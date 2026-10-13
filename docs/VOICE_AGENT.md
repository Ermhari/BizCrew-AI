# Seventh Voice Agent

## Responsibility

The Voice Agent is the seventh conversational agent in BizCrew AI. It accepts text or speech through the existing voice service, identifies application-help questions versus business goals, keeps conversation context, and returns a concise spoken response.

## Boundaries

- Application Q&A is answered only from the Voice Agent's documented knowledge.
- Business goals continue through the existing VoiceService and deterministic Orchestrator.
- The Voice Agent never directly selects or executes tools.
- The Voice Agent never approves consequential actions. Approval remains enforced by the backend approval service and the authenticated owner.
- Runtime status and integration connectivity must come from live health/status APIs; static documentation must not be presented as proof that an integration is live.
- Conversation sessions remain tenant-scoped.

## Current speech providers

- STT baseline: Faster-Whisper.
- TTS adapter: existing Edge-TTS provider with the current fallback behaviour.
- Tamil/Tanglish quality and fully open-source/local TTS are not yet claimed as production-ready. Benchmark a suitable Tamil TTS model before changing the default.

## Endpoints already exposed by the voice router

- POST /voice/turn: audio or form-text conversation.
- POST /voice/turn/text: JSON text turn.
- POST /voice/transcribe: transcription only.
- POST /voice/speak: TTS only.
- GET /voice/session/{session_id}: tenant-scoped session lookup.

## Validation

Unit tests cover intent classification and documented application answers. Full integration must additionally run the backend test suite and frontend build in the target environment. A passing unit test does not prove microphone, STT model downloads, TTS playback, LLM access, or real integrations are working.
