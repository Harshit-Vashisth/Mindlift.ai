import { useState } from "react";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { loginUserSchema, signupUserSchema, resetPasswordSchema, type LoginUser, type SignupUser, type ResetPassword } from "@shared/schema";
import { useMutation } from "@tanstack/react-query";
import { apiRequest } from "@/lib/queryClient";
import { useToast } from "@/hooks/use-toast";
import { useAuth } from "@/contexts/auth-context";
import { Eye, EyeOff } from "lucide-react";

interface LoginProps {
  onLoginSuccess: () => void;
}

export function Login({ onLoginSuccess }: LoginProps) {
  const [isSignup, setIsSignup] = useState(false);
  const [showLoginPassword, setShowLoginPassword] = useState(false);
  const [showSignupPassword, setShowSignupPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [showResetPassword, setShowResetPassword] = useState(false);
  const [showResetNewPassword, setShowResetNewPassword] = useState(false);
  const [showResetConfirmPassword, setShowResetConfirmPassword] = useState(false);
  const [resetPasswordOpen, setResetPasswordOpen] = useState(false);
  const { toast } = useToast();
  const { login } = useAuth();

  const loginForm = useForm<LoginUser>({
    resolver: zodResolver(loginUserSchema),
    defaultValues: {
      username: "",
      password: "",
    },
  });

  const signupForm = useForm<SignupUser>({
    resolver: zodResolver(signupUserSchema),
    defaultValues: {
      username: "",
      password: "",
      confirmPassword: "",
      email: "",
      firstName: "",
      lastName: "",
    },
  });

  const resetPasswordForm = useForm<ResetPassword>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: {
      username: "",
      newPassword: "",
      confirmPassword: "",
    },
  });

  const loginMutation = useMutation({
    mutationFn: async (data: LoginUser) => {
      return await login(data);
    },
    onSuccess: (user) => {
      toast({
        title: "Login Successful",
        description: `Welcome back, ${user.firstName || user.username}!`,
      });
      onLoginSuccess();
    },
    onError: (error: any) => {
      toast({
        title: "Login Failed",
        description: error.message || "Invalid username or password",
        variant: "destructive",
      });
    },
  });

  const signupMutation = useMutation({
    mutationFn: async (data: SignupUser) => {
      // Send the full payload incl. confirmPassword — the server's
      // signupUserSchema requires it (and re-checks the match), then strips it
      // before creating the user. Stripping it here caused a 400.
      const response = await apiRequest("POST", "/api/auth/signup", data);
      const user = await response.json();
      return user;
    },
    onSuccess: (user) => {
      toast({
        title: "Account Created",
        description: `Welcome to MindLift AI, ${user.username}!`,
      });
      // Set user in auth context after signup
      onLoginSuccess();
    },
    onError: (error: any) => {
      toast({
        title: "Signup Failed",
        description: error.message || "Failed to create account",
        variant: "destructive",
      });
    },
  });

  const onLoginSubmit = (data: LoginUser) => {
    loginMutation.mutate(data);
  };

  const onSignupSubmit = (data: SignupUser) => {
    signupMutation.mutate(data);
  };

  const resetPasswordMutation = useMutation({
    mutationFn: async (data: ResetPassword) => {
      const response = await apiRequest("POST", "/api/auth/reset-password", data);
      return await response.json();
    },
    onSuccess: () => {
      toast({
        title: "Password Reset Successfully",
        description: "You can now login with your new password",
      });
      setResetPasswordOpen(false);
      resetPasswordForm.reset();
    },
    onError: (error: any) => {
      toast({
        title: "Password Reset Failed",
        description: error.message || "Failed to reset password",
        variant: "destructive",
      });
    },
  });

  const onResetPasswordSubmit = (data: ResetPassword) => {
    resetPasswordMutation.mutate(data);
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <div className="flex-1 flex flex-col items-center justify-center px-6 py-8">
        {/* Logo and Brand */}
        <div className="text-center mb-8">
          <div className="flex justify-center mb-4">
            <Logo className="w-20 h-20" />
          </div>
          <h1 className="text-3xl font-bold mb-2">
            <span className="gradient-text">MindLift AI</span>
          </h1>
          <p className="text-muted-foreground text-sm">
            Your AI-Powered Depression Counselor
          </p>
        </div>

        {/* Auth Form */}
        <div className="w-full max-w-sm space-y-6">
          <div className="text-center">
            <h2 className="text-xl font-semibold mb-2">
              {isSignup ? "Create Account" : "Welcome Back"}
            </h2>
            <p className="text-sm text-muted-foreground">
              {isSignup 
                ? "Sign up to get started with MindLift AI" 
                : "Sign in to continue to MindLift AI"
              }
            </p>
          </div>

          {!isSignup ? (
            <Form {...loginForm}>
              <form onSubmit={loginForm.handleSubmit(onLoginSubmit)} className="space-y-4">
                <FormField
                  control={loginForm.control}
                  name="username"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Username</FormLabel>
                      <FormControl>
                        <Input 
                          placeholder="Enter your username" 
                          {...field} 
                          data-testid="input-username"
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={loginForm.control}
                  name="password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Password</FormLabel>
                      <FormControl>
                        <div className="relative">
                          <Input
                            type={showLoginPassword ? "text" : "password"}
                            placeholder="Enter your password"
                            {...field}
                            data-testid="input-password"
                            className="pr-10"
                          />
                          <button
                            type="button"
                            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                            onMouseDown={(e) => {
                              e.preventDefault();
                              setShowLoginPassword(true);
                            }}
                            onMouseUp={() => setShowLoginPassword(false)}
                            onMouseLeave={() => setShowLoginPassword(false)}
                            onTouchStart={(e) => {
                              e.preventDefault();
                              setShowLoginPassword(true);
                            }}
                            onTouchEnd={() => setShowLoginPassword(false)}
                            aria-label={showLoginPassword ? "Hide password" : "Show password"}
                          >
                            {showLoginPassword ? (
                              <EyeOff className="h-4 w-4" />
                            ) : (
                              <Eye className="h-4 w-4" />
                            )}
                          </button>
                        </div>
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <div className="flex justify-end">
                  <Dialog open={resetPasswordOpen} onOpenChange={setResetPasswordOpen}>
                    <DialogTrigger asChild>
                      <Button
                        variant="link"
                        className="text-xs text-muted-foreground hover:text-foreground p-0 h-auto"
                        type="button"
                      >
                        Forgot password?
                      </Button>
                    </DialogTrigger>
                    <DialogContent>
                      <DialogHeader>
                        <DialogTitle>Reset Password</DialogTitle>
                        <DialogDescription>
                          Enter your username and a new password to reset your account.
                        </DialogDescription>
                      </DialogHeader>
                      <Form {...resetPasswordForm}>
                        <form onSubmit={resetPasswordForm.handleSubmit(onResetPasswordSubmit)} className="space-y-4">
                          <FormField
                            control={resetPasswordForm.control}
                            name="username"
                            render={({ field }) => (
                              <FormItem>
                                <FormLabel>Username</FormLabel>
                                <FormControl>
                                  <Input placeholder="Enter your username" {...field} />
                                </FormControl>
                                <FormMessage />
                              </FormItem>
                            )}
                          />
                          <FormField
                            control={resetPasswordForm.control}
                            name="newPassword"
                            render={({ field }) => (
                              <FormItem>
                                <FormLabel>New Password</FormLabel>
                                <FormControl>
                                  <div className="relative">
                                    <Input
                                      type={showResetNewPassword ? "text" : "password"}
                                      placeholder="Enter new password"
                                      {...field}
                                      className="pr-10"
                                    />
                                    <button
                                      type="button"
                                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                                      onMouseDown={(e) => {
                                        e.preventDefault();
                                        setShowResetNewPassword(true);
                                      }}
                                      onMouseUp={() => setShowResetNewPassword(false)}
                                      onMouseLeave={() => setShowResetNewPassword(false)}
                                      onTouchStart={(e) => {
                                        e.preventDefault();
                                        setShowResetNewPassword(true);
                                      }}
                                      onTouchEnd={() => setShowResetNewPassword(false)}
                                      aria-label={showResetNewPassword ? "Hide password" : "Show password"}
                                    >
                                      {showResetNewPassword ? (
                                        <EyeOff className="h-4 w-4" />
                                      ) : (
                                        <Eye className="h-4 w-4" />
                                      )}
                                    </button>
                                  </div>
                                </FormControl>
                                <FormMessage />
                              </FormItem>
                            )}
                          />
                          <FormField
                            control={resetPasswordForm.control}
                            name="confirmPassword"
                            render={({ field }) => (
                              <FormItem>
                                <FormLabel>Confirm Password</FormLabel>
                                <FormControl>
                                  <div className="relative">
                                    <Input
                                      type={showResetConfirmPassword ? "text" : "password"}
                                      placeholder="Confirm new password"
                                      {...field}
                                      className="pr-10"
                                    />
                                    <button
                                      type="button"
                                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                                      onMouseDown={(e) => {
                                        e.preventDefault();
                                        setShowResetConfirmPassword(true);
                                      }}
                                      onMouseUp={() => setShowResetConfirmPassword(false)}
                                      onMouseLeave={() => setShowResetConfirmPassword(false)}
                                      onTouchStart={(e) => {
                                        e.preventDefault();
                                        setShowResetConfirmPassword(true);
                                      }}
                                      onTouchEnd={() => setShowResetConfirmPassword(false)}
                                      aria-label={showResetConfirmPassword ? "Hide password" : "Show password"}
                                    >
                                      {showResetConfirmPassword ? (
                                        <EyeOff className="h-4 w-4" />
                                      ) : (
                                        <Eye className="h-4 w-4" />
                                      )}
                                    </button>
                                  </div>
                                </FormControl>
                                <FormMessage />
                              </FormItem>
                            )}
                          />
                          <Button
                            type="submit"
                            className="w-full"
                            disabled={resetPasswordMutation.isPending}
                          >
                            {resetPasswordMutation.isPending ? "Resetting..." : "Reset Password"}
                          </Button>
                        </form>
                      </Form>
                    </DialogContent>
                  </Dialog>
                </div>
                <Button
                  type="submit"
                  className="w-full"
                  disabled={loginMutation.isPending || !loginForm.watch("username") || !loginForm.watch("password")}
                  data-testid="button-login"
                >
                  {loginMutation.isPending ? "Signing in..." : "Sign In"}
                </Button>
              </form>
            </Form>
          ) : (
            <Form {...signupForm}>
              <form onSubmit={signupForm.handleSubmit(onSignupSubmit)} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <FormField
                    control={signupForm.control}
                    name="firstName"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>First Name</FormLabel>
                        <FormControl>
                          <Input
                            placeholder="First name"
                            value={field.value ?? ""}
                            onChange={field.onChange}
                            onBlur={field.onBlur}
                            name={field.name}
                            ref={field.ref}
                            data-testid="input-firstname"
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={signupForm.control}
                    name="lastName"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Last Name</FormLabel>
                        <FormControl>
                          <Input
                            placeholder="Last name"
                            value={field.value ?? ""}
                            onChange={field.onChange}
                            onBlur={field.onBlur}
                            name={field.name}
                            ref={field.ref}
                            data-testid="input-lastname"
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
                {/* Email — reimplemented as a plain UNCONTROLLED input via
                    react-hook-form register(). The browser owns the value, so it
                    always accepts typing/editing/deleting and can't get locked. */}
                <div className="space-y-2">
                  <label htmlFor="signup-email" className="text-sm font-medium leading-none">
                    Email
                  </label>
                  <Input
                    id="signup-email"
                    type="text"
                    placeholder="Enter your email"
                    autoComplete="off"
                    data-testid="input-email"
                    {...signupForm.register("email")}
                  />
                  {signupForm.formState.errors.email && (
                    <p className="text-sm font-medium text-destructive">
                      {signupForm.formState.errors.email.message as string}
                    </p>
                  )}
                </div>
                <FormField
                  control={signupForm.control}
                  name="username"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Username</FormLabel>
                      <FormControl>
                        <Input 
                          placeholder="Choose a username" 
                          {...field} 
                          data-testid="input-signup-username"
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={signupForm.control}
                  name="password"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Password</FormLabel>
                      <FormControl>
                        <div className="relative">
                          <Input
                            type={showSignupPassword ? "text" : "password"}
                            placeholder="Create a password"
                            {...field}
                            data-testid="input-signup-password"
                            className="pr-10"
                          />
                          <button
                            type="button"
                            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                            onMouseDown={(e) => {
                              e.preventDefault();
                              setShowSignupPassword(true);
                            }}
                            onMouseUp={() => setShowSignupPassword(false)}
                            onMouseLeave={() => setShowSignupPassword(false)}
                            onTouchStart={(e) => {
                              e.preventDefault();
                              setShowSignupPassword(true);
                            }}
                            onTouchEnd={() => setShowSignupPassword(false)}
                            aria-label={showSignupPassword ? "Hide password" : "Show password"}
                          >
                            {showSignupPassword ? (
                              <EyeOff className="h-4 w-4" />
                            ) : (
                              <Eye className="h-4 w-4" />
                            )}
                          </button>
                        </div>
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <FormField
                  control={signupForm.control}
                  name="confirmPassword"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Confirm Password</FormLabel>
                      <FormControl>
                        <div className="relative">
                          <Input
                            type={showConfirmPassword ? "text" : "password"}
                            placeholder="Confirm your password"
                            {...field}
                            data-testid="input-confirm-password"
                            className="pr-10"
                          />
                          <button
                            type="button"
                            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
                            onMouseDown={(e) => {
                              e.preventDefault();
                              setShowConfirmPassword(true);
                            }}
                            onMouseUp={() => setShowConfirmPassword(false)}
                            onMouseLeave={() => setShowConfirmPassword(false)}
                            onTouchStart={(e) => {
                              e.preventDefault();
                              setShowConfirmPassword(true);
                            }}
                            onTouchEnd={() => setShowConfirmPassword(false)}
                            aria-label={showConfirmPassword ? "Hide password" : "Show password"}
                          >
                            {showConfirmPassword ? (
                              <EyeOff className="h-4 w-4" />
                            ) : (
                              <Eye className="h-4 w-4" />
                            )}
                          </button>
                        </div>
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
                <Button 
                  type="submit" 
                  className="w-full"
                  disabled={signupMutation.isPending}
                  data-testid="button-signup"
                >
                  {signupMutation.isPending ? "Creating account..." : "Create Account"}
                </Button>
              </form>
            </Form>
          )}

          <div className="text-center">
            <Button
              variant="ghost"
              onClick={() => setIsSignup(!isSignup)}
              className="text-sm text-muted-foreground hover:text-foreground"
              data-testid="button-toggle-auth"
            >
              {isSignup 
                ? "Already have an account? Sign in" 
                : "Don't have an account? Sign up"
              }
            </Button>
          </div>

          {/* Sample Credentials */}
          <div className="bg-muted p-4 rounded-lg text-center">
            <p className="text-xs text-muted-foreground font-medium mb-2">
              Sample Login Credentials:
            </p>
            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">
                Username: <span className="font-mono font-medium">demo</span> | Password: <span className="font-mono font-medium">demo123</span>
              </p>
              <p className="text-xs text-muted-foreground">
                Username: <span className="font-mono font-medium">harshit</span> | Password: <span className="font-mono font-medium">12345678</span>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}