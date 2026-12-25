const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("electronAPI", {
  openImageDialog: () => ipcRenderer.invoke("dialog:openImage"),
});
