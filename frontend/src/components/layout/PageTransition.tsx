"use client";

import { ReactNode, useEffect, useState } from "react";
import { usePathname } from "next/navigation";

interface PageTransitionProps {
  children: ReactNode;
}

export default function PageTransition({ children }: PageTransitionProps) {
  const pathname = usePathname();
  const [isTransitioning, setIsTransitioning] = useState(false);

  useEffect(() => {
    setIsTransitioning(true);
    const timer = setTimeout(() => {
      setIsTransitioning(false);
    }, 300);

    return () => clearTimeout(timer);
  }, [pathname]);

  return (
    <div 
      className={`
        transition-all duration-300 ease-out
        ${isTransitioning 
          ? 'opacity-0 transform translate-y-4 scale-[0.98]' 
          : 'opacity-100 transform translate-y-0 scale-100'
        }
      `}
    >
      {children}
    </div>
  );
}