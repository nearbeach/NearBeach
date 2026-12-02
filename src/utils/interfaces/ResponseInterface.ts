import type {CustomerInterface} from "@/utils/interfaces/stores/CustomerInterface.ts";
import type {ObjectInterface} from "@/utils/interfaces/stores/ObjectInterface.ts";

export interface ResponseInterface {
    count: number,
    next: null | string,
    previous: null | string,
    results: null | CustomerInterface[] | ObjectInterface[],
}