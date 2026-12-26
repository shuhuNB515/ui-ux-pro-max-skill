import { expect, test } from '@playwright/test';
import { access, mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { copyFolders, copyTree } from '../../src/utils/extract.js';

for (const folder of ["O'Brien", 'dir "$(touch injected)"', 'work [2026]']) {
  test(`copyTree copies nested files without shell parsing and keeps exclusions for ${JSON.stringify(folder)}`, async () => {
    const scratch = await mkdtemp(join(tmpdir(), 'uipro-copy-'));
    try {
      const src = join(scratch, folder, 'src');
      const dst = join(scratch, folder, 'dst');
      await mkdir(join(src, 'sub'), { recursive: true });
      await writeFile(join(src, 'sub', 'keep.txt'), 'ok');
      await writeFile(join(src, 'settings.local.json'), '{}');

      await copyTree(src, dst, (p) => basename(p) !== 'settings.local.json');

      expect(await readFile(join(dst, 'sub', 'keep.txt'), 'utf8')).toBe('ok');
      await expect(access(join(dst, 'settings.local.json'))).rejects.toThrow();
    } finally {
      await rm(scratch, { recursive: true, force: true });
    }
  });
}

test('copyFolders excludes settings.local.json and handles shell metacharacters', async () => {
  const scratch = await mkdtemp(join(tmpdir(), 'uipro-copyfolders-'));
  try {
    const src = join(scratch, 'src');
    const dst = join(scratch, 'dir "$(nope)"');
    await mkdir(join(src, '.claude', 'skills'), { recursive: true });
    await writeFile(join(src, '.claude', 'skills', 'a.md'), 'hello');
    await writeFile(join(src, '.claude', 'settings.local.json'), '{}');

    const copied = await copyFolders(src, dst, 'claude');

    expect(copied).toEqual(['.claude']);
    expect(await readFile(join(dst, '.claude', 'skills', 'a.md'), 'utf8')).toBe('hello');
    await expect(access(join(dst, '.claude', 'settings.local.json'))).rejects.toThrow();
  } finally {
    await rm(scratch, { recursive: true, force: true });
  }
});
