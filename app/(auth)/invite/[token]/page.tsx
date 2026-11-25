import { AuthFrame } from "@/components/auth-frame";
import { InviteForm } from "@/components/invite-form";

// 예시 화면이라 초대 토큰은 읽지 않고 가짜 이메일을 보여 준다. 서버가 붙으면 토큰으로 초대 여부와 만료를 확인한다.
export default function InvitePage() {
  return (
    <AuthFrame title="초대 수락" description="비밀번호를 정하면 바로 쓸 수 있어요.">
      <InviteForm email="yeonguwon@example.com" />
    </AuthFrame>
  );
}
