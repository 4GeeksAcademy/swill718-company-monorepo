const assert = require('node:assert/strict');
const { test } = require('node:test');
const { chromium, expect } = require('@playwright/test');

test('supplier dashboard actions', async (t) => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined,
    args: ['--disable-dev-shm-usage'],
  });

  try {
    for (const legacy of [false, true]) {
      await t.test(legacy ? 'legacy inline handlers' : 'current click handlers', async () => {
        const page = await browser.newPage();
        const errors = [];
        const patches = [];
        await page.addInitScript(() => localStorage.setItem('trackflow_access_token', 'fixture-token'));
        await page.route('**/auth/me', async (route) => {
          await route.fulfill({ json: { id: 'fixture-user', email: 'supplier-test@example.com' } });
        });
        let supplier = {
          id: 'fixture-1',
          name: 'Fictional Test Carrier',
          country: 'USA',
          currency: 'USD',
          categories: ['carrier_last_mile'],
          rate_per_shipment: 7.45,
          status: 'active',
          service_zone: '',
          contact_email: '',
          notes: '',
          updated_at: '2026-12-11T12:00:00',
        };
        page.on('pageerror', (error) => errors.push(error.message));
        await page.route('**/api/suppliers**', async (route) => {
          const request = route.request();
          if (request.method() === 'GET') {
            await route.fulfill({ json: [supplier] });
          } else if (request.method() === 'PATCH') {
            assert.equal(new URL(request.url()).pathname, '/api/suppliers/fixture-1');
            const payload = request.postDataJSON();
            patches.push(payload);
            supplier = { ...supplier, ...payload };
            await route.fulfill({ json: supplier });
          } else {
            await route.fulfill({ status: 405 });
          }
        });

        async function clickAction(action, handler) {
          const button = page.locator(`[data-action="${action}"]`);
          if (legacy) {
            await button.evaluate((element, functionName) => {
              const clone = element.cloneNode(true);
              clone.setAttribute('onclick', `${functionName}('${element.dataset.id}')`);
              element.replaceWith(clone);
            }, handler);
          }
          await button.click();
        }

        try {
          await page.goto(process.env.SUPPLIER_URL || 'http://127.0.0.1:3000/');
          await expect(page.getByText(supplier.name, { exact: true })).toBeVisible();

          await clickAction('edit', 'editSupplier');
          await expect(page.locator('#supplier-modal')).toHaveClass('modal open');
          await expect(page.locator('#supplier-name')).toHaveValue(supplier.name);
          await page.locator('#supplier-name').fill('Updated Fictional Carrier');
          await page.getByRole('button', { name: 'Save Supplier', exact: true }).click();
          await expect(page.locator('#supplier-modal')).toHaveClass('modal');
          await expect(page.locator('#success-message')).toContainText('Supplier updated');
          await expect(page.getByText('Updated Fictional Carrier', { exact: true })).toBeVisible();
          assert.equal(patches.length, 1);
          assert.equal(patches[0].name, 'Updated Fictional Carrier');

          page.once('dialog', (dialog) => dialog.dismiss());
          await clickAction('toggle-status', 'toggleSupplierStatus');
          assert.equal(patches.length, 1, 'cancelled suspension must not send a PATCH');

          page.once('dialog', (dialog) => dialog.accept());
          await clickAction('toggle-status', 'toggleSupplierStatus');
          await expect(page.locator('[data-action="toggle-status"]')).toContainText('Activate');
          assert.equal(patches.length, 2);
          assert.equal(patches[1].status, 'suspended');

          page.once('dialog', (dialog) => dialog.accept());
          await clickAction('toggle-status', 'toggleSupplierStatus');
          await expect(page.locator('[data-action="toggle-status"]')).toContainText('Suspend');
          assert.equal(patches.length, 3);
          assert.equal(patches[2].status, 'active');

          page.once('dialog', (dialog) => dialog.dismiss());
          await clickAction('update-rate', 'updateRate');
          assert.equal(patches.length, 3, 'cancelled rate update must not send a PATCH');

          let invalidRateAlert = false;
          const rejectInvalidRate = async (dialog) => {
            if (dialog.type() === 'prompt') {
              await dialog.accept('12abc');
            } else {
              invalidRateAlert = true;
              await dialog.dismiss();
            }
          };
          page.on('dialog', rejectInvalidRate);
          await clickAction('update-rate', 'updateRate');
          await expect.poll(() => invalidRateAlert).toBe(true);
          page.off('dialog', rejectInvalidRate);
          assert.equal(patches.length, 3, 'invalid rate must not send a PATCH');

          page.once('dialog', (dialog) => dialog.accept('9.25'));
          await clickAction('update-rate', 'updateRate');
          await expect(page.locator('.currency')).toHaveText('9.25 USD');
          assert.equal(patches.length, 4);
          assert.deepEqual(patches[3], { rate_per_shipment: 9.25 });
          assert.deepEqual(errors, [], 'buttons must not raise ReferenceError or other page errors');
        } finally {
          await page.close();
        }
      });
    }
  } finally {
    await browser.close();
  }
});
