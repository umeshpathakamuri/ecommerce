import { useQuery } from "@tanstack/react-query"
import { useContext } from "react"
import { Navigate } from "react-router"
import { AppSidebar } from "~/components/app-sidebar"
import { Button } from "~/components/ui/button"
import { Input } from "~/components/ui/input"
import { Label } from "~/components/ui/label"
import Loading from "~/components/ui/loading"
import { Separator } from "~/components/ui/separator"
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from "~/components/ui/sidebar"
import { AuthContext } from "~/contexts/AuthContext"
import api from "~/lib/api"

export default function AccountPage() {

  const { token, user, logout } = useContext(AuthContext)

  const { isLoading, isError, data, refetch } = useQuery({
    queryKey: ["account", token, user],
    queryFn: async () => {
      if (!user) return null
      if (user === "seller") {
        const { data } = await api.seller.getSellerProfile()
        return data
      } else if (user === "partner") {
        const { data } = await api.partner.getDeliveryPartnerProfile()
        return data
      }
      return null
    },
    retry: 2,
    enabled: !!user && !!token && (user === "seller" || user === "partner"),
  })

  if (!token) {
    return <Navigate to="/" />
  }

  if (isError) {
    return (
      <div className="flex flex-col gap-4 h-screen items-center justify-center">
        <h1 className="text-2xl font-bold">Error loading account details</h1>
        <p className="text-muted-foreground text-sm">Your session may have expired or database was reset.</p>
        <div className="flex gap-2">
          <Button onClick={() => refetch()}>Retry</Button>
          <Button variant="outline" onClick={logout}>Log In Again</Button>
        </div>
      </div>
    )
  }

  return (
    <SidebarProvider
      style={
        {
          "--sidebar-width": "19rem",
        } as React.CSSProperties
      }
    >
      <AppSidebar currentRoute="Account" />
      <SidebarInset>
        <header className="flex h-16 shrink-0 items-center gap-2 px-4">
          <SidebarTrigger className="-ml-1" />
          <Separator
            orientation="vertical"
            className="mr-2 data-[orientation=vertical]:h-4"
          />
          <h2>Account</h2>
        </header>
        <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
          {
            isLoading ? <Loading /> : (
              <div className="flex flex-col gap-4 max-w-[400px]">
                <Label htmlFor="name">Name</Label>
                <Input id="name" value={data?.name ?? "..."} readOnly />
                <Label htmlFor="email">Email</Label>
                <Input id="email" value={data?.email ?? "..."} readOnly />
                <Button className="w-min ml-auto" onClick={logout}>Log Out</Button>
              </div>
            )
          }
        </div>
      </SidebarInset>
    </SidebarProvider>
  )
}
