import { createCipheriv, createDecipheriv, randomBytes } from 'crypto';

const algorithm = 'aes-256-gcm';

function getKey(): Buffer {
  const secret = process.env.FIELD_ENCRYPTION_KEY ?? process.env.JWT_SECRET ?? 'smartschool-default-key';
  return Buffer.from(secret.padEnd(32, '0').slice(0, 32));
}

export function encryptText(value: string): { encrypted: string; iv: string; tag: string } {
  const iv = randomBytes(12);
  const cipher = createCipheriv(algorithm, getKey(), iv);
  const encrypted = Buffer.concat([cipher.update(value, 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();
  return { encrypted: encrypted.toString('base64'), iv: iv.toString('base64'), tag: tag.toString('base64') };
}

export function decryptText(payload: { encrypted: string; iv: string; tag: string }): string {
  const decipher = createDecipheriv(algorithm, getKey(), Buffer.from(payload.iv, 'base64'));
  decipher.setAuthTag(Buffer.from(payload.tag, 'base64'));
  const decrypted = Buffer.concat([
    decipher.update(Buffer.from(payload.encrypted, 'base64')),
    decipher.final(),
  ]);
  return decrypted.toString('utf8');
}
