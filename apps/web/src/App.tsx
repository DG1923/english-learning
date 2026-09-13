import { useEffect, useState } from "react"
import { Button } from "@/components/ui/button"

export default function App() {
  const [status, setStatus] = useState("checking…")

  useEffect(() => {
    fetch("/api/health")
      .then((response) => response.json())
      .then((body: { status?: string }) => setStatus(body.status ?? "unknown"))
      .catch(() => setStatus("unreachable"))
  }, [])

  return (
    <main className="min-h-screen p-8">
      <h1 className="text-2xl font-semibold">English Learning</h1>
      <p className="mt-2 text-neutral-600">API health: {status}</p>
      <Button className="mt-4" type="button" onClick={() => location.reload()}>
        Refresh
      </Button>
    </main>
  )
}
