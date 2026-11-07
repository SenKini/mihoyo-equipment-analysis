/** 跨页面的轻量 UI 状态：目前只有「添加角色」弹窗的开关。 */

import { defineStore } from "pinia";

export const useUiStore = defineStore("ui", {
  state: () => ({
    addCharacterOpen: false,
  }),
});
