/*
 * Input jam selalu format 24 jam (laptop maupun mobile).
 *
 * <input type="time"> mengikuti bahasa/region perangkat, sehingga di sebagian
 * perangkat muncul AM/PM. Skrip ini mengganti setiap input jam dengan dua
 * pilihan Jam (00-23) dan Menit (00-59). Input aslinya diubah menjadi hidden
 * dengan name, id dan nilai yang sama (format HH:MM), jadi form dan skrip lain
 * tetap bekerja seperti sebelumnya.
 *
 * Otomatis untuk semua input jam saat halaman dimuat. Untuk HTML yang dibuat
 * belakangan (mis. isi modal), panggil window.initTime24(elemenPembungkus).
 */
(function () {
    function pad(n) {
        return (n < 10 ? '0' : '') + n;
    }

    function parseTime(value) {
        var m = /^\s*(\d{1,2})[:.](\d{1,2})/.exec(value || '');
        if (!m) return null;
        var h = parseInt(m[1], 10);
        var min = parseInt(m[2], 10);
        if (h > 23 || min > 59) return null;
        return { h: pad(h), m: pad(min) };
    }

    function buildSelect(max, selected, label, cls) {
        var select = document.createElement('select');
        select.className = cls;
        select.setAttribute('aria-label', label);
        var empty = document.createElement('option');
        empty.value = '';
        empty.textContent = '--';
        select.appendChild(empty);
        for (var i = 0; i <= max; i++) {
            var opt = document.createElement('option');
            opt.value = pad(i);
            opt.textContent = pad(i);
            if (opt.value === selected) opt.selected = true;
            select.appendChild(opt);
        }
        return select;
    }

    function convert(input) {
        if (input.dataset.time24 === 'done') return;
        input.dataset.time24 = 'done';

        var parsed = parseTime(input.value);
        var locked = input.disabled || input.readOnly;
        var selectCls = 'form-select' + (/form-control-sm/.test(input.className) ? ' form-select-sm' : '');

        var hour = buildSelect(23, parsed ? parsed.h : '', 'Jam', selectCls);
        var minute = buildSelect(59, parsed ? parsed.m : '', 'Menit', selectCls);
        hour.style.flex = '1 1 0';
        minute.style.flex = '1 1 0';
        hour.style.minWidth = '0';
        minute.style.minWidth = '0';
        if (input.id) {
            hour.id = input.id + '-hour';
            minute.id = input.id + '-minute';
        }
        if (input.required) {
            hour.required = true;
            minute.required = true;
        }
        if (locked) {
            hour.disabled = true;
            minute.disabled = true;
        }

        var sep = document.createElement('span');
        sep.textContent = ':';
        sep.style.fontWeight = '600';

        var wrap = document.createElement('div');
        wrap.className = 'time24 d-flex align-items-center';
        wrap.style.gap = '0.35rem';
        wrap.appendChild(hour);
        wrap.appendChild(sep);
        wrap.appendChild(minute);

        // Label yang menunjuk input jam sekarang menunjuk pilihan Jam.
        if (input.id) {
            var labels = document.querySelectorAll('label[for="' + input.id + '"]');
            for (var i = 0; i < labels.length; i++) labels[i].setAttribute('for', hour.id);
        }

        input.parentNode.insertBefore(wrap, input.nextSibling);
        input.type = 'hidden';
        input.required = false;

        function sync() {
            if (hour.value && !minute.value) minute.value = '00';
            input.value = hour.value && minute.value ? hour.value + ':' + minute.value : '';
            input.dispatchEvent(new Event('change', { bubbles: true }));
        }
        hour.addEventListener('change', sync);
        minute.addEventListener('change', sync);
    }

    function initTime24(root) {
        var scope = root || document;
        var inputs = scope.querySelectorAll('input[type="time"]');
        for (var i = 0; i < inputs.length; i++) convert(inputs[i]);
    }

    window.initTime24 = initTime24;
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () { initTime24(); });
    } else {
        initTime24();
    }
})();
