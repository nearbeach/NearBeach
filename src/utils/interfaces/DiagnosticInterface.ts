export type StorageName = "local" | "s3" | "azure";

export interface DiagnosticConfigurationInterface {
    storage: {
        active: StorageName,
        s3: Record<string, boolean>,
        azure: Record<string, boolean>,
    },
    email: {
        backend: string,
        settings: Record<string, boolean>,
    },
    hosts: {
        allowed_hosts: string[],
        csrf_trusted_origins: string[],
    },
    debug: boolean,
}

export type UploadStepName = "upload" | "download" | "compare" | "clean_up";

export interface UploadStepInterface {
    name: UploadStepName,
    ok: boolean,
    detail: string,
}

export interface UploadResultInterface {
    ok: boolean,
    steps: UploadStepInterface[],
}
