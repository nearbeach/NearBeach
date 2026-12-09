import type {UserSettingLevelInterface} from "@/utils/interfaces/stores/UserSettingLevelInterface.ts";

export type UserSettingInterface = {
	can_drag: boolean,
	levels: UserSettingLevelInterface[],
};