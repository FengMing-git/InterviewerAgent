"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, type ComponentType } from "react";

type RouteProps = { component: ComponentType<{ id: string }> };

// 静态导出的面试相关页面均使用 ?id=；切换场次时清空旧页面数据。
export function InterviewRoute(props: RouteProps) {
  return (
    <Suspense fallback={<p className="p-6">加载中……</p>}>
      <QueryRoute {...props} />
    </Suspense>
  );
}

function QueryRoute({ component: Component }: RouteProps) {
  const id = useSearchParams().get("id");
  return id && /^[1-9]\d*$/.test(id)
    ? <Component key={id} id={id} />
    : <p className="p-6">面试编号无效。<Link href="/">返回首页</Link></p>;
}
