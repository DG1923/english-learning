import { useEffect, useState } from "react"
import { AppNav } from "@/components/app-nav"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { VocabularyPage } from "@/features/vocabulary/VocabularyPage"
import { VoicePage } from "@/features/voice/VoicePage"
import { isVocabularyEnabled } from "@/lib/features"

export default function App() {
  const [path, setPath] = useState(
    typeof window !== "undefined" ? window.location.pathname : "/",
  )

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname)
    window.addEventListener("popstate", onPop)
    return () => window.removeEventListener("popstate", onPop)
  }, [])

  const vocabularyEnabled = isVocabularyEnabled()

  let page = <ShadowingPage />
  if (path.startsWith("/vocabulary") && vocabularyEnabled) {
    page = <VocabularyPage />
  } else if (path.startsWith("/voice")) {
    page = <VoicePage />
  }

  if (!vocabularyEnabled) {
    return page
  }

  return (
    <>
      <AppNav currentPath={path} />
      {page}
    </>
  )
}
