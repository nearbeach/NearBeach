import type {SettingDataInterface} from "@/utils/interfaces/stores/SettingDataInterface.ts";

export type UserSettingInterface = {
	object_id: number | null,
	setting_data: SettingDataInterface,
	setting_type: string,
};
