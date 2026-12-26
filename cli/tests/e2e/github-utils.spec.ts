import { expect, test } from '@playwright/test';
import { getAssetUrl, getLatestRelease } from '../../src/utils/github.js';

test('getAssetUrl encodes special tag characters and tolerates missing assets', () => {
  expect(
    getAssetUrl({ tag_name: 'release/v1.0#rc?1', assets: [] } as never)
  ).toBe('https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/archive/refs/tags/release/v1.0%23rc%3F1.zip');

  expect(
    getAssetUrl({ tag_name: 'v2.5.0' } as never)
  ).toBe('https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/archive/refs/tags/v2.5.0.zip');
});

test('getLatestRelease reports unknown instead of Invalid Date on malformed x-ratelimit-reset', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response('rate limited', {
      status: 403,
      headers: { 'x-ratelimit-remaining': '0', 'x-ratelimit-reset': 'not-a-timestamp' },
    });
  try {
    await expect(getLatestRelease()).rejects.toThrow(/Resets at unknown\./);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
