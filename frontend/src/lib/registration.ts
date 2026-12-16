"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

// 静态发布也以服务器当前配置为准；加载或请求失败时不展示注册表单。
export function useRegistrationEnabled(): boolean | null {
  const [enabled, setEnabled] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    api<{ enabled: boolean }>("/auth/registration-status")
      .then((status) => {
        if (active) setEnabled(status?.enabled === true);
      })
      .catch(() => {
        if (active) setEnabled(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return enabled;
}
