'use client';

import React from 'react';
import { useDeliberationStore } from '../store/use-deliberation-store';
import ExecutiveView from '../components/ade/executive-view';
import StudioView from '../components/ade/studio-view';

export default function Home() {
  const { viewMode } = useDeliberationStore();

  return (
    <main className="flex-1 flex flex-col min-h-0 overflow-hidden bg-[#050510]">
      {viewMode === 'executive' ? <ExecutiveView /> : <StudioView />}
    </main>
  );
}
