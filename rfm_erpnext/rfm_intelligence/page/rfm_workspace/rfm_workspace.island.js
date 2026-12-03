import { mountVueIsland } from "@framework/ui/island";

import Page from "./rfm_workspace.vue";

export const mount = (el, context) => mountVueIsland(el, { ...context, component: Page });
