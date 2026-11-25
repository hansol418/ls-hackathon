// 뼈대용 첫 화면. 실제 화면 구성은 UJ·IA(원준)가 정해지면 바꾼다.
export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col justify-center gap-4 px-6 py-24">
      <h1 className="text-2xl font-semibold">요구↔시험 대조 도구</h1>
      <p className="text-zinc-600 dark:text-zinc-400">
        고객 요구와 시험 결과를 대조해 누락과 부분 검증을 찾습니다. 지금은 뼈대 앱입니다.
      </p>
      <p className="text-sm text-zinc-500">
        엔진 상태 확인: <a className="underline" href="/api/py/health">/api/py/health</a>
      </p>
    </main>
  );
}
