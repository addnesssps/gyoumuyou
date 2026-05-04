const App = {
    currentPage: 'dashboard',
    chart: null,

    async init() {
        this.bindNavigation();
        await this.showPage('dashboard');
    },

    bindNavigation() {
        document.querySelectorAll('.sidebar-nav a').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const page = link.dataset.page;
                this.showPage(page);
            });
        });
    },

    async showPage(page) {
        this.currentPage = page;

        document.querySelectorAll('.sidebar-nav a').forEach(a => a.classList.remove('active'));
        document.querySelector(`.sidebar-nav a[data-page="${page}"]`)?.classList.add('active');

        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.getElementById(`page-${page}`)?.classList.add('active');

        switch(page) {
            case 'dashboard': await this.loadDashboard(); break;
            case 'sales': await this.loadSales(); break;
            case 'menu': await this.loadMenu(); break;
            case 'inventory': await this.loadInventory(); break;
            case 'staff': await this.loadStaff(); break;
            case 'shifts': await this.loadShifts(); break;
        }
    },

    async api(url, method = 'GET', body = null) {
        const opts = { method, headers: { 'Content-Type': 'application/json' } };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(url, opts);
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || 'エラーが発生しました');
        }
        return res.json();
    },

    formatCurrency(n) {
        return new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY', maximumFractionDigits: 0 }).format(n);
    },

    formatNumber(n) {
        return new Intl.NumberFormat('ja-JP').format(n);
    },

    // === DASHBOARD ===
    async loadDashboard() {
        try {
            const data = await this.api('/api/dashboard');
            this.renderDashboard(data);
        } catch (e) {
            console.error(e);
        }
    },

    renderDashboard(d) {
        document.getElementById('kpi-today-revenue').textContent = this.formatCurrency(d.today.revenue);
        document.getElementById('kpi-today-customers').textContent = this.formatNumber(d.today.customers) + '人';
        document.getElementById('kpi-today-avg').textContent = this.formatCurrency(d.today.average_spend);
        document.getElementById('kpi-today-cost').textContent = d.today.cost_ratio + '%';

        document.getElementById('kpi-month-revenue').textContent = this.formatCurrency(d.month.revenue);
        document.getElementById('kpi-month-cost').textContent = d.month.cost_ratio + '%';
        document.getElementById('kpi-month-labor').textContent = d.month.labor_ratio + '%';

        const growthEl = document.getElementById('kpi-month-growth');
        const g = d.month.growth_vs_prev_month;
        growthEl.textContent = (g >= 0 ? '+' : '') + g + '%';
        growthEl.className = 'sub ' + (g >= 0 ? 'positive' : 'negative');

        const alertEl = document.getElementById('dashboard-alerts');
        if (d.alerts.low_stock_count > 0) {
            alertEl.innerHTML = `<div class="alert-banner alert-warning">
                <span>&#9888;</span> <strong>${d.alerts.low_stock_count}件</strong>の在庫が最低在庫数以下です。在庫管理ページで確認してください。
            </div>`;
        } else {
            alertEl.innerHTML = '';
        }

        const shiftHtml = d.today_shifts.length > 0
            ? `<table><thead><tr><th>名前</th><th>役割</th><th>出勤</th><th>退勤</th></tr></thead><tbody>
                ${d.today_shifts.map(s => `<tr><td>${s.staff_name}</td><td><span class="badge badge-info">${s.role}</span></td><td>${s.start_time.slice(0,5)}</td><td>${s.end_time.slice(0,5)}</td></tr>`).join('')}
               </tbody></table>`
            : '<div class="empty-state"><p>本日のシフトはまだ登録されていません</p></div>';
        document.getElementById('today-shifts').innerHTML = shiftHtml;

        this.renderSalesChart(d.recent_sales);
    },

    renderSalesChart(data) {
        const ctx = document.getElementById('salesChart');
        if (!ctx) return;

        if (this.chart) this.chart.destroy();

        this.chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.map(d => {
                    const dt = new Date(d.date);
                    return (dt.getMonth()+1) + '/' + dt.getDate();
                }),
                datasets: [{
                    label: '売上',
                    data: data.map(d => d.revenue),
                    backgroundColor: 'rgba(37, 99, 235, 0.7)',
                    borderRadius: 4,
                    yAxisID: 'y',
                }, {
                    label: '来客数',
                    data: data.map(d => d.customers),
                    type: 'line',
                    borderColor: '#f59e0b',
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    pointRadius: 3,
                    tension: 0.3,
                    yAxisID: 'y1',
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'top' } },
                scales: {
                    y: {
                        position: 'left',
                        ticks: { callback: v => '¥' + (v/1000) + 'k' },
                    },
                    y1: {
                        position: 'right',
                        grid: { drawOnChartArea: false },
                        ticks: { callback: v => v + '人' },
                    },
                },
            },
        });
    },

    // === SALES ===
    async loadSales() {
        try {
            const data = await this.api('/api/sales?limit=60');
            this.renderSalesTable(data);
        } catch(e) { console.error(e); }
    },

    renderSalesTable(sales) {
        const tbody = document.getElementById('sales-tbody');
        if (sales.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">データがありません</td></tr>';
            return;
        }
        tbody.innerHTML = sales.map(s => `
            <tr>
                <td class="nowrap">${s.sales_date}</td>
                <td class="text-right font-mono">${this.formatCurrency(s.total_revenue)}</td>
                <td class="text-right">${s.customer_count}人</td>
                <td class="text-right font-mono">${this.formatCurrency(s.average_spend)}</td>
                <td class="text-right"><span class="badge ${s.cost_ratio > 35 ? 'badge-danger' : s.cost_ratio > 30 ? 'badge-warning' : 'badge-success'}">${s.cost_ratio}%</span></td>
                <td>${s.weather}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="App.deleteSales(${s.id})">削除</button>
                </td>
            </tr>
        `).join('');
    },

    openSalesModal() {
        document.getElementById('sales-form').reset();
        document.getElementById('sales-date').value = new Date().toISOString().split('T')[0];
        document.getElementById('sales-modal').classList.add('active');
    },

    closeSalesModal() {
        document.getElementById('sales-modal').classList.remove('active');
    },

    async submitSales(e) {
        e.preventDefault();
        const form = document.getElementById('sales-form');
        const data = {
            sales_date: form.querySelector('#sales-date').value,
            customer_count: parseInt(form.querySelector('#sales-customers').value) || 0,
            total_revenue: parseFloat(form.querySelector('#sales-revenue').value) || 0,
            total_cost: parseFloat(form.querySelector('#sales-cost').value) || 0,
            labor_cost: parseFloat(form.querySelector('#sales-labor').value) || 0,
            other_cost: parseFloat(form.querySelector('#sales-other-cost').value) || 0,
            weather: form.querySelector('#sales-weather').value,
            memo: form.querySelector('#sales-memo').value,
        };

        try {
            await this.api('/api/sales', 'POST', data);
            this.closeSalesModal();
            await this.loadSales();
        } catch(e) { alert(e.message); }
    },

    async deleteSales(id) {
        if (!confirm('この売上データを削除しますか？')) return;
        try {
            await this.api(`/api/sales/${id}`, 'DELETE');
            await this.loadSales();
        } catch(e) { alert(e.message); }
    },

    // === MENU ===
    async loadMenu() {
        try {
            const data = await this.api('/api/menu?active_only=false');
            this.renderMenuTable(data);
        } catch(e) { console.error(e); }
    },

    renderMenuTable(items) {
        const tbody = document.getElementById('menu-tbody');
        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center">メニューが登録されていません</td></tr>';
            return;
        }

        const categoryLabels = { food: '料理', drink: 'ドリンク', dessert: 'デザート', other: 'その他' };
        tbody.innerHTML = items.map(i => `
            <tr style="${!i.is_active ? 'opacity: 0.5' : ''}">
                <td>${i.name}</td>
                <td><span class="badge badge-info">${categoryLabels[i.category] || i.category}</span></td>
                <td class="text-right font-mono">${this.formatCurrency(i.selling_price)}</td>
                <td class="text-right font-mono">${this.formatCurrency(i.cost_price)}</td>
                <td class="text-right"><span class="badge ${i.cost_ratio > 35 ? 'badge-danger' : i.cost_ratio > 30 ? 'badge-warning' : 'badge-success'}">${i.cost_ratio}%</span></td>
                <td>${i.is_active ? '<span class="badge badge-success">有効</span>' : '<span class="badge badge-danger">無効</span>'}</td>
            </tr>
        `).join('');
    },

    openMenuModal() {
        document.getElementById('menu-form').reset();
        document.getElementById('menu-modal').classList.add('active');
    },

    closeMenuModal() {
        document.getElementById('menu-modal').classList.remove('active');
    },

    async submitMenu(e) {
        e.preventDefault();
        const form = document.getElementById('menu-form');
        const data = {
            name: form.querySelector('#menu-name').value,
            category: form.querySelector('#menu-category').value,
            selling_price: parseFloat(form.querySelector('#menu-selling-price').value) || 0,
            cost_price: parseFloat(form.querySelector('#menu-cost-price').value) || 0,
            description: form.querySelector('#menu-description').value,
        };

        try {
            await this.api('/api/menu', 'POST', data);
            this.closeMenuModal();
            await this.loadMenu();
        } catch(e) { alert(e.message); }
    },

    // === INVENTORY ===
    async loadInventory() {
        try {
            const data = await this.api('/api/inventory');
            this.renderInventoryTable(data);
        } catch(e) { console.error(e); }
    },

    renderInventoryTable(items) {
        const tbody = document.getElementById('inventory-tbody');
        if (items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">在庫品目が登録されていません</td></tr>';
            return;
        }

        const categoryLabels = {
            meat: '肉', fish: '魚', vegetable: '野菜', dairy: '乳製品',
            grain: '穀物', seasoning: '調味料', beverage: '飲料', other: 'その他'
        };

        tbody.innerHTML = items.map(i => `
            <tr>
                <td>${i.name}</td>
                <td><span class="badge badge-info">${categoryLabels[i.category] || i.category}</span></td>
                <td class="text-right font-mono">${i.current_stock} ${i.unit}</td>
                <td class="text-right">${i.min_stock} ${i.unit}</td>
                <td>${i.is_low_stock ? '<span class="badge badge-danger">要発注</span>' : '<span class="badge badge-success">OK</span>'}</td>
                <td class="text-right font-mono">${this.formatCurrency(i.cost_per_unit)}</td>
                <td>${i.supplier_name}</td>
            </tr>
        `).join('');
    },

    openInventoryModal() {
        document.getElementById('inventory-form').reset();
        document.getElementById('inventory-modal').classList.add('active');
    },

    closeInventoryModal() {
        document.getElementById('inventory-modal').classList.remove('active');
    },

    async submitInventory(e) {
        e.preventDefault();
        const form = document.getElementById('inventory-form');
        const data = {
            name: form.querySelector('#inv-name').value,
            category: form.querySelector('#inv-category').value,
            unit: form.querySelector('#inv-unit').value,
            current_stock: parseFloat(form.querySelector('#inv-current').value) || 0,
            min_stock: parseFloat(form.querySelector('#inv-min').value) || 0,
            cost_per_unit: parseFloat(form.querySelector('#inv-cost').value) || 0,
            supplier_name: form.querySelector('#inv-supplier').value,
        };

        try {
            await this.api('/api/inventory', 'POST', data);
            this.closeInventoryModal();
            await this.loadInventory();
        } catch(e) { alert(e.message); }
    },

    // === STAFF ===
    async loadStaff() {
        try {
            const data = await this.api('/api/staff?active_only=false');
            this.renderStaffTable(data);
        } catch(e) { console.error(e); }
    },

    renderStaffTable(staffList) {
        const tbody = document.getElementById('staff-tbody');
        if (staffList.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center">スタッフが登録されていません</td></tr>';
            return;
        }

        tbody.innerHTML = staffList.map(s => `
            <tr style="${!s.is_active ? 'opacity: 0.5' : ''}">
                <td>${s.name}</td>
                <td><span class="badge badge-info">${s.role}</span></td>
                <td class="text-right font-mono">${this.formatCurrency(s.hourly_wage)}/h</td>
                <td>${s.is_active ? '<span class="badge badge-success">在籍</span>' : '<span class="badge badge-danger">退職</span>'}</td>
            </tr>
        `).join('');
    },

    openStaffModal() {
        document.getElementById('staff-form').reset();
        document.getElementById('staff-modal').classList.add('active');
    },

    closeStaffModal() {
        document.getElementById('staff-modal').classList.remove('active');
    },

    async submitStaff(e) {
        e.preventDefault();
        const form = document.getElementById('staff-form');
        const data = {
            name: form.querySelector('#staff-name').value,
            role: form.querySelector('#staff-role').value,
            hourly_wage: parseFloat(form.querySelector('#staff-wage').value) || 0,
        };

        try {
            await this.api('/api/staff', 'POST', data);
            this.closeStaffModal();
            await this.loadStaff();
        } catch(e) { alert(e.message); }
    },

    // === SHIFTS ===
    async loadShifts() {
        try {
            const today = new Date().toISOString().split('T')[0];
            const weekLater = new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0];
            const data = await this.api(`/api/staff/shifts?start_date=${today}&end_date=${weekLater}`);
            this.renderShiftsTable(data);

            const staffList = await this.api('/api/staff');
            const sel = document.getElementById('shift-staff-id');
            sel.innerHTML = staffList.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
        } catch(e) { console.error(e); }
    },

    renderShiftsTable(shifts) {
        const tbody = document.getElementById('shifts-tbody');
        if (shifts.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">シフトが登録されていません</td></tr>';
            return;
        }

        tbody.innerHTML = shifts.map(s => `
            <tr>
                <td class="nowrap">${s.shift_date}</td>
                <td>${s.staff_name}</td>
                <td><span class="badge badge-info">${s.staff_role}</span></td>
                <td>${s.start_time.slice(0,5)} - ${s.end_time.slice(0,5)}</td>
                <td class="text-right">${s.work_hours}h</td>
                <td class="text-right font-mono">${App.formatCurrency(s.labor_cost)}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="App.deleteShift(${s.id})">削除</button>
                </td>
            </tr>
        `).join('');
    },

    openShiftModal() {
        document.getElementById('shift-form').reset();
        document.getElementById('shift-date').value = new Date().toISOString().split('T')[0];
        document.getElementById('shift-modal').classList.add('active');
    },

    closeShiftModal() {
        document.getElementById('shift-modal').classList.remove('active');
    },

    async submitShift(e) {
        e.preventDefault();
        const form = document.getElementById('shift-form');
        const data = {
            staff_id: parseInt(form.querySelector('#shift-staff-id').value),
            shift_date: form.querySelector('#shift-date').value,
            start_time: form.querySelector('#shift-start').value + ':00',
            end_time: form.querySelector('#shift-end').value + ':00',
            break_minutes: parseInt(form.querySelector('#shift-break').value) || 0,
            memo: form.querySelector('#shift-memo').value,
        };

        try {
            await this.api('/api/staff/shifts', 'POST', data);
            this.closeShiftModal();
            await this.loadShifts();
        } catch(e) { alert(e.message); }
    },

    async deleteShift(id) {
        if (!confirm('このシフトを削除しますか？')) return;
        try {
            await this.api(`/api/staff/shifts/${id}`, 'DELETE');
            await this.loadShifts();
        } catch(e) { alert(e.message); }
    },
};

document.addEventListener('DOMContentLoaded', () => App.init());
