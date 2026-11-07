/** 版本信息：程序、静态数据、规则数据。 */

import { request } from "./http";

export interface Meta {
  app: string;
  app_version: string;
  data_version: string;
  rules_version: string;
  games: string;
}

export const metaApi = {
  get: () => request<Meta>("/meta"),
};
