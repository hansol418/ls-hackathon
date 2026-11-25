import { AuthFrame } from "@/components/auth-frame";
import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <AuthFrame title="로그인" description="관리자가 정해 준 아이디와 비밀번호로 들어와요.">
      <LoginForm />
    </AuthFrame>
  );
}
