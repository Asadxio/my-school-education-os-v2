"use client"

import * as React from "react"
import { useRouter } from "next/navigation"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import * as z from "zod"
import { useAuth } from "../../context/AuthContext"
import { Button } from "../../components/ui/Button"
import { Input } from "../../components/ui/Input"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../../components/ui/Card"
import { Spinner } from "../../components/ui/Spinner"
import { Building2 } from "lucide-react"

const loginSchema = z.object({
  email: z.string().email("Invalid email address"),
  password: z.string().min(6, "Password must be at least 6 characters"),
  tenantId: z.string().min(1, "Please select an organization"),
})

type LoginFormValues = z.infer<typeof loginSchema>

export default function LoginPage() {
  const router = useRouter()
  const { login, tenants, switchTenant, activeTenantId, isAuthenticated } = useAuth()
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null)
  const [isPending, setIsPending] = React.useState(false)

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
      tenantId: activeTenantId,
    },
  })

  React.useEffect(() => {
    if (isAuthenticated) {
      router.push("/dashboard")
    }
  }, [isAuthenticated, router])

  const onSubmit = async (data: LoginFormValues) => {
    setIsPending(true)
    setErrorMsg(null)
    try {
      switchTenant(data.tenantId)
      const success = await login(data.email, data.password)
      if (success) {
        router.push("/dashboard")
      } else {
        setErrorMsg("Invalid credentials. Try: admin@myschool.com / password")
      }
    } catch {
      setErrorMsg("An unexpected error occurred. Please try again.")
    } finally {
      setIsPending(false)
    }
  }

  return (
    <div className="flex-1 flex items-center justify-center p-4 bg-slate-950">
      <Card className="w-full max-w-md bg-slate-900 border-slate-800 text-slate-100 shadow-xl">
        <CardHeader className="space-y-1 text-center">
          <div className="flex justify-center mb-2">
            <Building2 className="h-10 w-10 text-indigo-400" />
          </div>
          <CardTitle className="text-2xl font-bold tracking-tight text-white">
            Welcome to Education OS
          </CardTitle>
          <CardDescription className="text-slate-400">
            Select your institution and enter your credentials to login
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {/* Tenant Selector */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-300">Institution / Tenant</label>
              <select
                {...register("tenantId")}
                onChange={(e) => {
                  setValue("tenantId", e.target.value)
                  switchTenant(e.target.value)
                }}
                className="w-full bg-slate-800 border border-slate-700 text-slate-200 py-2 px-3 rounded-md text-sm focus:outline-none focus:ring-1 focus:ring-indigo-500"
              >
                {tenants.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
              {errors.tenantId && (
                <p className="text-xs text-red-400 font-medium">{errors.tenantId.message}</p>
              )}
            </div>

            {/* Email Field */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-300">Email Address</label>
              <Input
                type="email"
                placeholder="name@myschool.com"
                className="bg-slate-800 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-indigo-500"
                {...register("email")}
              />
              {errors.email && (
                <p className="text-xs text-red-400 font-medium">{errors.email.message}</p>
              )}
            </div>

            {/* Password Field */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-300">Password</label>
              <Input
                type="password"
                placeholder="••••••••"
                className="bg-slate-800 border-slate-700 text-slate-100 placeholder:text-slate-500 focus-visible:ring-indigo-500"
                {...register("password")}
              />
              {errors.password && (
                <p className="text-xs text-red-400 font-medium">{errors.password.message}</p>
              )}
            </div>

            {errorMsg && (
              <div className="p-3 bg-red-950/30 border border-red-900 rounded text-xs text-red-400 text-center font-medium">
                {errorMsg}
              </div>
            )}

            <Button
              type="submit"
              className="w-full bg-indigo-600 hover:bg-indigo-700 text-white flex items-center justify-center"
              disabled={isPending}
            >
              {isPending ? <Spinner size="sm" className="mr-2" /> : "Sign In"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
