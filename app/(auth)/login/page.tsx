import { AuthFrame } from "@/components/auth-frame";
import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <AuthFrame title="로그인" description="이메일과 비밀번호로 들어와요.">
      <LoginForm />
    </AuthFrame>
  );
}
