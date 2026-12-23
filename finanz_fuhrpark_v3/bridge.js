// The frozen 2.7.2 editor runs in an isolated document, never against a V2 server.
login = async () => {
  if (window !== parent) parent.location.reload()
}
const ensureSaved = async () => {
  await saveChain
  if (dirty || formBusy || lastError || conflicted)
    throw Error(lastError || 'Bitte vor dem Wechsel speichern.')
}
window.workspace = {
  async start(password, mode, blob) {
    const info = await api('revision')
    revision = info.revision
    let next
    if (mode === 'open') {
      salt = un64(info.salt)
      key = await derive(password, salt)
      const remote = await api('open', { key })
      revision = remote.revision
      persistedKey = key
      next = remote.state
    } else {
      if (revision) throw Error('Es existieren bereits Daten. Bitte neu laden.')
      if (mode === 'restore') {
        const saved = await unpack(blob, password)
        next = saved.d
        key = saved.k
        salt = saved.s
      } else {
        salt = crypto.getRandomValues(new Uint8Array(16))
        key = await derive(password, salt)
        next = makeDemo()
        if (mode === 'empty') {
          next = {
            version: 1,
            demo: false,
            accounts: [
              { id: 'a0', name: 'Girokonto', start: 0, startDate: today() },
            ],
            categories: next.categories,
            tx: [],
          }
        }
      }
      await guardedWrite(await pack(next, key, salt), key)
    }
    workshopStart()
    data = next
    fleetInit()
    touch()
    return structuredClone(data)
  },
  async verify(value, pass) {
    if (
      pass
        ? (await derive(value, salt)) !== key
        : !(await checkViewPin(data.financePin, value))
    )
      throw Error('Eingabe stimmt nicht.')
    financeAccess = data.financePin
  },
  relock() {
    financeAccess = null
  },
  touch,
  async commit(next) {
    await ensureSaved()
    if (dlg.open) throw Error('Dialog noch geöffnet.')
    const copy = structuredClone(next)
    autoBank(copy, ensureOrders(extendFleet(copy.fleet)))
    const remote = await api('commit', {
      state: copy,
      key,
      salt: b64(salt),
      revision,
    })
    revision = remote.revision
    const granted = financeAccess && financeAccess === data.financePin
    data = copy
    financeAccess = granted ? data.financePin : null
    return structuredClone(data)
  },
  async backup() {
    await ensureSaved()
    download(
      'Finanz-Fuhrpark-3-' + today() + '.json',
      await pack(data, key, salt),
    )
  },
  overview(id, y, mode) {
    const f = data.fleet,
      c = f.cars.find((c) => c.id === id)
    if (!c) return null
    const { rows, total, km } = fleetCostData(c, f, y, mode)
    return { rows, total, km, value: vehicleValueAt(c) }
  },
  orders() {
    return data.fleet.orders.map((o) => {
      const v = orderView(data.fleet, o)
      return { ...v, total: orderTotal(v) }
    })
  },
  show(tab, id, action, target) {
    touch()
    fleetId = id || null
    year = 'all'
    month = 'all'
    account = 'all'
    query = ''
    groupFilter = 'all'
    activeModule = fleetSections.includes(tab) ? 'fleet' : 'finance'
    if (activeModule === 'fleet') {
      page = 'Fuhrpark'
      fleetTab = tab
    } else if (
      ['Import', 'Kategorien', 'Datensicherung', 'Finanz-PIN'].includes(tab)
    ) {
      page = 'Einstellungen'
      settingsTab = tab
    } else page = tab
    if (tab === 'Bestellungen') selectedOrder = target || null
    render()
    if (action === 'editTx') editTx(target)
    else if (action === 'transfer') transferForm()
    else if (action === 'opening')
      openingDialog(data.accounts.find((a) => a.id === target))
    else if (['edit-fuel', 'edit-service', 'oem-detail'].includes(action))
      Array.from(document.querySelectorAll('[data-' + action + ']'))
        .find((b) => b.getAttribute('data-' + action) === target)
        ?.click()
    else if (action) document.getElementById(action)?.click()
  },
  async finish() {
    if (dlg.open) throw Error('Bitte den Dialog abschließen oder abbrechen.')
    await ensureSaved()
    const remote = await api('revision')
    if (remote.revision !== revision)
      throw Error('Daten auf einem anderen Gerät geändert. Bitte neu laden.')
    root.innerHTML = ''
    return structuredClone(data)
  },
  async lock() {
    await ensureSaved()
    location.reload()
  },
}
