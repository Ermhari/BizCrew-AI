/**
 * Audio playback controller for base64 synthesized TTS responses with barge-in support.
 */

export class VoiceAudioPlayer {
  private currentAudio: HTMLAudioElement | null = null;
  private onEndedCallback: (() => void) | null = null;

  /**
   * Plays a base64 encoded audio string (MP3 or WAV).
   * Stops any currently playing audio before starting.
   */
  public playBase64Audio(
    base64Data: string,
    contentType: string = 'audio/mpeg',
    onEnded?: () => void
  ): void {
    this.stopAudio();

    if (!base64Data) {
      if (onEnded) onEnded();
      return;
    }

    try {
      const audioSrc = `data:${contentType};base64,${base64Data}`;
      const audio = new Audio(audioSrc);
      this.currentAudio = audio;
      this.onEndedCallback = onEnded || null;

      audio.onended = () => {
        this.currentAudio = null;
        if (this.onEndedCallback) {
          this.onEndedCallback();
          this.onEndedCallback = null;
        }
      };

      audio.onerror = (e) => {
        console.warn('Audio playback error:', e);
        this.currentAudio = null;
        if (this.onEndedCallback) {
          this.onEndedCallback();
          this.onEndedCallback = null;
        }
      };

      audio.play().catch((err) => {
        console.warn('Audio play request interrupted or blocked:', err);
        if (this.onEndedCallback) {
          this.onEndedCallback();
          this.onEndedCallback = null;
        }
      });
    } catch (err) {
      console.error('Failed to initialize audio element:', err);
      if (onEnded) onEnded();
    }
  }

  /**
   * Immediately halts audio playback (barge-in / interruption).
   */
  public stopAudio(): void {
    if (this.currentAudio) {
      try {
        this.currentAudio.pause();
        this.currentAudio.currentTime = 0;
      } catch (e) {
        // Ignore pause errors
      }
      this.currentAudio = null;
    }
    if (this.onEndedCallback) {
      this.onEndedCallback();
      this.onEndedCallback = null;
    }
  }

  /**
   * Returns true if audio is actively playing.
   */
  public isPlaying(): boolean {
    return this.currentAudio !== null && !this.currentAudio.paused;
  }
}

export const globalAudioPlayer = new VoiceAudioPlayer();
