import fs from 'fs';
import path from 'path';

afterAll(() => {
  const uploadDir = path.resolve(process.cwd(), process.env.UPLOAD_DIR ?? './test/uploads');
  fs.rmSync(uploadDir, { recursive: true, force: true });
});