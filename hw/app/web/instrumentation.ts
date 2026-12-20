// B12 · เปิด migration + Dispatcher ตอน server เริ่ม (เฉพาะ runtime nodejs)
export async function register() {
  if (process.env.NEXT_RUNTIME === 'nodejs') {
    const { migrate } = await import('./db/migrate');
    await migrate();
    const { startDispatcher } = await import('./dispatcher');
    startDispatcher();
  }
}
