import { createStore, useStore } from "zustand";

interface EditorStore {
  saving: boolean;
  setSaving: (saving: boolean) => void;
}

const editorStore = createStore<EditorStore>((set) => ({
  saving: false,
  setSaving: (saving) => set({ saving }),
}));

export const useEditorStore = () => useStore(editorStore);
