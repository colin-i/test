import { Plugin } from "@opencode/plugin"

const TEXT = `Run exactly this code:
const result = await search({ namespace: "mem0", limit: 10 }); JSON.stringify(result);
Then reply with only the number of functions in the mem0 namespace.`

// caută recursiv primul șir de forma ses_...
const findSessionID = (v: unknown, depth = 0): string | undefined => {
  if (v == null || depth > 5) return undefined
  if (typeof v === "string") return v.startsWith("ses_") ? v : undefined
  if (typeof v === "object") {
    for (const x of Object.values(v as object)) {
      const r = findSessionID(x, depth + 1)
      if (r) return r
    }
  }
  return undefined
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

export default Plugin.define({
  id: "mem0-start",
  async setup(ctx) {
    const controller = new AbortController()
    const seen = new Set<string>()
    const starting = new Set<string>() // sesiuni al căror pas de pornire încă rulează
    const sent = new Set<string>() // sesiuni în care prompt-ul de pornire a fost trimis

    const finish = (sid: string) => {
      starting.delete(sid)
      sent.delete(sid)
    }

    // cât timp rulează pasul de pornire, mesajele tale așteaptă la coadă
    await ctx.session.hook("prompt", (event: any) => {
      const sid = findSessionID(event)
      if (sid && starting.has(sid)) event.delivery = "queue"
    })

    const start = async (sessionID: string) => {
      setTimeout(() => finish(sessionID), 120_000) // plasă de siguranță
      for (let i = 0; i < 5; i++) {
        try {
          const info: any = await ctx.session.get({ sessionID })
          if (info?.parentID ?? info?.parentId) return finish(sessionID) // sub-sesiune
          await ctx.session.prompt({ sessionID, text: TEXT })
          sent.add(sessionID)
          return
        } catch {
          await sleep(500)
        }
      }
      finish(sessionID)
      await ctx.session
        .synthetic({ sessionID, text: "[mem0-start] nu am putut trimite prompt-ul" })
        .catch(() => {})
    }

    void (async () => {
      for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
        const type = String((event as any).type)
        if (type === "session.idle") {
          const sid = findSessionID(event)
          if (sid && sent.has(sid)) finish(sid)
          continue
        }
        if (type !== "session.created") continue
        const sessionID = findSessionID(event)
        if (!sessionID || seen.has(sessionID)) continue
        seen.add(sessionID)
        starting.add(sessionID)
        void start(sessionID)
      }
    })()

    return () => controller.abort()
  },
})
