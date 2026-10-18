import { useEffect, useState } from "react"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { VoicePage } from "@/features/voice/VoicePage"

export default function App() {
  const [path, setPath] = useState(
    typeof window !== "undefined" ? window.location.pathname : "/",
  )

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname)
    window.addEventListener("popstate", onPop)
    return () => window.removeEventListener("popstate", onPop)
  }, [])

  if (path.startsWith("/voice")) {
    return <VoicePage />
  }
  return <ShadowingPage />
}
