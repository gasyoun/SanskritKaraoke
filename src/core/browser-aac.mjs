/** WebCodecs MP4 requires AAC-LC in addition to an AVC video encoder.
 * Query the exact decoded format before encoding any video frames. */
export async function browserAacConfig(sampleRate, numberOfChannels, Encoder = globalThis.AudioEncoder) {
  const config = {codec: 'mp4a.40.2', sampleRate, numberOfChannels, bitrate: 128_000};
  if (typeof Encoder !== 'function' || typeof Encoder.isConfigSupported !== 'function'
      || !(await Encoder.isConfigSupported(config)).supported) {
    throw new Error('Браузер не кодирует этот звук в AAC для MP4. Сохраните сессию или PNG; для MP4 откройте сессию и аудио в браузере с поддержкой AAC.');
  }
  return config;
}
