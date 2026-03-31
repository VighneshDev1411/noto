import { createStore, useStore } from "zustand";

interface SidebarStore {
  collapsed: boolean;
  width: number;
  expandedPageIds: Set<string>;
  toggleCollapsed: () => void;
  setWidth: (width: number) => void;
  togglePage: (id: string) => void;
  expandPage: (id: string) => void;
  collapsePage: (id: string) => void;
}

const sidebarStore = createStore<SidebarStore>((set) => ({
  collapsed: false,
  width: 240,
  expandedPageIds: new Set<string>(),
  toggleCollapsed: () => set((s) => ({ collapsed: !s.collapsed })),
  setWidth: (width) => set({ width: Math.min(400, Math.max(180, width)) }),
  togglePage: (id) =>
    set((s) => {
      const next = new Set(s.expandedPageIds);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return { expandedPageIds: next };
    }),
  expandPage: (id) =>
    set((s) => {
      const next = new Set(s.expandedPageIds);
      next.add(id);
      return { expandedPageIds: next };
    }),
  collapsePage: (id) =>
    set((s) => {
      const next = new Set(s.expandedPageIds);
      next.delete(id);
      return { expandedPageIds: next };
    }),
}));

export const useSidebarStore = () => useStore(sidebarStore);
