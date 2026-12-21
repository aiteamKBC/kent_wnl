// Document-scoped memory: survives SPA navigation, but resets on a fresh page load.
// Do not persist this in storage: a reload or newly opened link should play again.
const finished = new Set<string>()

export const hasFinishedHomeVideo = (key: string) => finished.has(key)

export function finishHomeVideo(key: string) {
  finished.add(key)
}
