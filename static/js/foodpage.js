// 海产品列表管理模块
var allProducts, products, currentPage, rowsPerPage, productGrid, searchInput, sortSelect, filterStatus;

// 通过卡片点击筛选
function filterByCard(card, status) {
    // 更新卡片激活状态
    document.querySelectorAll('.stat-card').forEach(function(c) {
        c.classList.remove('active');
    });
    card.classList.add('active');
    
    // 同步更新下拉框选择
    if (filterStatus) {
        filterStatus.value = status;
        // 触发筛选
        var event = new Event('change');
        filterStatus.dispatchEvent(event);
    }
}

document.addEventListener('DOMContentLoaded', function () {
    // 解析数据
    var jsonString = JSON.parse(document.getElementById('response_data').textContent);
    allProducts = JSON.parse(jsonString);
    products = allProducts.slice(); // 当前显示的产品列表

    currentPage = 1;
    rowsPerPage = 12; // 每页显示12个卡片

    productGrid = document.getElementById('productGrid');
    searchInput = document.getElementById('searchInput');
    sortSelect = document.getElementById('sortSelect');
    filterStatus = document.getElementById('filterStatus');

    // 统计信息
    updateStatistics();

    // 初始显示
    displayProducts(currentPage);
    setupPagination();

    // 搜索功能
    searchInput.addEventListener('input', function() {
        var keyword = this.value.toLowerCase();
        products = allProducts.filter(function(item) {
            return item.class_name.toLowerCase().includes(keyword) ||
                   item.production_time.includes(keyword);
        });
        currentPage = 1;
        displayProducts(currentPage);
        setupPagination();
    });

    // 排序功能
    sortSelect.addEventListener('change', function() {
        var sortBy = this.value;
        products.sort(function(a, b) {
            switch(sortBy) {
                case 'newest':
                    return new Date(b.production_time) - new Date(a.production_time);
                case 'oldest':
                    return new Date(a.production_time) - new Date(b.production_time);
                case 'quantity-high':
                    return b.quantity - a.quantity;
                case 'quantity-low':
                    return a.quantity - b.quantity;
                case 'name':
                    return a.class_name.localeCompare(b.class_name, 'zh-CN');
                default:
                    return 0;
            }
        });
        currentPage = 1;
        displayProducts(currentPage);
        setupPagination();
    });

    // 状态筛选
    filterStatus.addEventListener('change', function() {
        var status = this.value;
        var keyword = searchInput.value.toLowerCase();
        
        // 同步更新卡片激活状态
        document.querySelectorAll('.stat-card').forEach(function(c) {
            c.classList.remove('active');
            if (c.dataset.filter === status) {
                c.classList.add('active');
            }
        });
        
        products = allProducts.filter(function(item) {
            var matchKeyword = item.class_name.toLowerCase().includes(keyword) ||
                              item.production_time.includes(keyword);
            
            if (status === 'all') return matchKeyword;
            
            var now = new Date();
            var expDate = new Date(item.expiration_time);
            var isExpired = expDate < now;
            
            if (status === 'sold') return matchKeyword && item.state == 1;
            if (status === 'unsold') return matchKeyword && item.state == 0 && !isExpired;
            if (status === 'expired') return matchKeyword && item.state == 0 && isExpired;
            
            return matchKeyword;
        });
        currentPage = 1;
        displayProducts(currentPage);
        setupPagination();
    });

    // 更新统计信息
    function updateStatistics() {
        var total = allProducts.length;
        var sold = 0;
        var unsold = 0;
        var expired = 0;
        var now = new Date();

        allProducts.forEach(function(item) {
            if (item.state == 1) {
                sold++;
            } else {
                var expDate = new Date(item.expiration_time);
                if (expDate < now) {
                    expired++;
                } else {
                    unsold++;
                }
            }
        });

        document.getElementById('statTotal').textContent = total;
        document.getElementById('statSold').textContent = sold;
        document.getElementById('statUnsold').textContent = unsold;
        document.getElementById('statExpired').textContent = expired;
    }

    // 显示产品卡片
    function displayProducts(page) {
        var start = (page - 1) * rowsPerPage;
        var end = start + rowsPerPage;
        var paginatedItems = products.slice(start, end);

        productGrid.innerHTML = '';

        if (paginatedItems.length === 0) {
            productGrid.innerHTML = '<div class="no-data"><i class="glyphicon glyphicon-inbox"></i><p>暂无符合条件的产品</p></div>';
            return;
        }

        paginatedItems.forEach(function(item) {
            var card = createProductCard(item);
            productGrid.appendChild(card);
        });
    }

    // 创建产品卡片
    function createProductCard(item) {
        var now = new Date();
        var expDate = new Date(item.expiration_time);
        var isExpired = expDate < now && item.state == 0;
        var isSold = item.state == 1;

        // 计算剩余天数
        var daysLeft = Math.ceil((expDate - now) / (1000 * 60 * 60 * 24));

        // 根据状态确定样式
        var statusClass = '';
        var statusText = '';
        var statusIcon = '';
        
        if (isSold) {
            statusClass = 'status-sold';
            statusText = '已售出';
            statusIcon = 'glyphicon-ok-circle';
        } else if (isExpired) {
            statusClass = 'status-expired';
            statusText = '已过期';
            statusIcon = 'glyphicon-remove-circle';
        } else if (daysLeft <= 7) {
            statusClass = 'status-warning';
            statusText = '即将过期';
            statusIcon = 'glyphicon-warning-sign';
        } else {
            statusClass = 'status-fresh';
            statusText = '新鲜';
            statusIcon = 'glyphicon-leaf';
        }

        // 获取海产品图标
        var productIcon = getProductIcon(item.class_name);

        var card = document.createElement('div');
        card.className = 'product-card ' + statusClass;
        card.dataset.productId = item.product_id;

        card.innerHTML = 
            '<div class="card-header">' +
                '<div class="product-icon">' + productIcon + '</div>' +
                '<div class="product-name">' + item.class_name + '</div>' +
                '<span class="status-badge ' + statusClass + '">' +
                    '<i class="glyphicon ' + statusIcon + '"></i> ' + statusText +
                '</span>' +
            '</div>' +
            '<div class="card-body">' +
                '<div class="info-row">' +
                    '<span class="info-label"><i class="glyphicon glyphicon-scale"></i> 数量</span>' +
                    '<span class="info-value">' + Number(item.quantity).toFixed(2) + ' kg</span>' +
                '</div>' +
                '<div class="info-row">' +
                    '<span class="info-label"><i class="glyphicon glyphicon-map-marker"></i> 产地</span>' +
                    '<span class="info-value">' + Number(item.lat).toFixed(2) + '°, ' + Number(item.lng).toFixed(2) + '°</span>' +
                '</div>' +
                '<div class="info-row">' +
                    '<span class="info-label"><i class="glyphicon glyphicon-calendar"></i> 生产</span>' +
                    '<span class="info-value">' + item.production_time + '</span>' +
                '</div>' +
                '<div class="info-row">' +
                    '<span class="info-label"><i class="glyphicon glyphicon-time"></i> 保质期至</span>' +
                    '<span class="info-value ' + (isExpired ? 'text-danger' : (daysLeft <= 7 ? 'text-warning' : '')) + '">' + 
                        item.expiration_time + 
                        (!isSold && !isExpired ? ' (' + daysLeft + '天)' : '') +
                    '</span>' +
                '</div>' +
            '</div>' +
            '<div class="card-footer">' +
                '<span class="view-detail">查看详情 <i class="glyphicon glyphicon-chevron-right"></i></span>' +
            '</div>';

        // 点击跳转
        card.addEventListener('click', function() {
            window.location.href = '/seafood/product/' + item.product_id + '/';
        });

        return card;
    }

    // 根据产品名称返回对应图标
    function getProductIcon(name) {
        var icons = {
            '虾': '🦐',
            '蟹': '🦀',
            '鱼': '🐟',
            '贝': '🐚',
            '蚝': '🦪',
            '龙虾': '🦞',
            '章鱼': '🐙',
            '鱿鱼': '🦑',
            '海参': '🥒',
            '海带': '🌿',
            '紫菜': '🌿'
        };
        
        for (var key in icons) {
            if (name.includes(key)) {
                return icons[key];
            }
        }
        return '🐠'; // 默认图标
    }

    // 设置分页
    function setupPagination() {
        var totalPages = Math.ceil(products.length / rowsPerPage);
        var pagination = document.getElementById('pagination');
        pagination.innerHTML = '';

        if (totalPages <= 1) return;

        // 上一页
        var prevLi = document.createElement('li');
        prevLi.className = currentPage === 1 ? 'disabled' : '';
        prevLi.innerHTML = '<a href="#" aria-label="Previous"><span aria-hidden="true">&laquo;</span></a>';
        prevLi.addEventListener('click', function(e) {
            e.preventDefault();
            if (currentPage > 1) {
                currentPage--;
                displayProducts(currentPage);
                setupPagination();
                scrollToTop();
            }
        });
        pagination.appendChild(prevLi);

        // 页码
        var startPage = Math.max(1, currentPage - 2);
        var endPage = Math.min(totalPages, startPage + 4);
        
        if (endPage - startPage < 4) {
            startPage = Math.max(1, endPage - 4);
        }

        for (var i = startPage; i <= endPage; i++) {
            var li = document.createElement('li');
            li.className = i === currentPage ? 'active' : '';
            li.innerHTML = '<a href="#">' + i + '</a>';
            (function(pageNum) {
                li.addEventListener('click', function(e) {
                    e.preventDefault();
                    currentPage = pageNum;
                    displayProducts(currentPage);
                    setupPagination();
                    scrollToTop();
                });
            })(i);
            pagination.appendChild(li);
        }

        // 下一页
        var nextLi = document.createElement('li');
        nextLi.className = currentPage === totalPages ? 'disabled' : '';
        nextLi.innerHTML = '<a href="#" aria-label="Next"><span aria-hidden="true">&raquo;</span></a>';
        nextLi.addEventListener('click', function(e) {
            e.preventDefault();
            if (currentPage < totalPages) {
                currentPage++;
                displayProducts(currentPage);
                setupPagination();
                scrollToTop();
            }
        });
        pagination.appendChild(nextLi);

        // 显示当前页信息
        var pageInfo = document.getElementById('pageInfo');
        if (pageInfo) {
            pageInfo.textContent = '第 ' + currentPage + ' / ' + totalPages + ' 页，共 ' + products.length + ' 条';
        }
    }

    // 滚动到顶部
    function scrollToTop() {
        document.querySelector('.product-section').scrollIntoView({ behavior: 'smooth' });
    }
});
