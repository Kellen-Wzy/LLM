const { createApp } = Vue;
const API_BASE = '';

createApp({
  data() {
    return {
      files: [],           // [{file, previewUrl, originalName, serverName, status, result, error}]
      isDragOver: false,
      analyzing: false,
      submittingFeedback: false,
      message: { text: '', type: '' },
      enlargedImage: null,
    };
  },
  computed: {
    doneCount() {
      return this.files.filter(f => f.status === 'done').length;
    },
    totalGoods() {
      return this.files
        .filter(f => f.status === 'done' && f.result)
        .reduce((sum, f) => sum + f.result.length, 0);
    },
  },
  methods: {
    statusText(s) {
      return { pending: '排队中', analyzing: '分析中', done: '已完成', error: '失败' }[s] || s;
    },

    // ===== 文件选择 =====
    onFileSelect(e) {
      this.addFiles(Array.from(e.target.files));
      e.target.value = '';
    },
    onDrop(e) {
      this.isDragOver = false;
      this.addFiles(Array.from(e.dataTransfer.files));
    },
    addFiles(fileList) {
      const imageExts = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp'];
      for (const file of fileList) {
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        if (imageExts.includes(ext)) {
          this.files.push({
            file,
            previewUrl: URL.createObjectURL(file),
            originalName: file.name,
            serverName: null,
            status: 'pending',
            result: null,
            error: null,
          });
        } else if (['.zip', '.rar', '.7z'].includes(ext)) {
          // 压缩包：先用占位卡片，上传后后端解压
          this.files.push({
            file,
            previewUrl: null,
            originalName: file.name,
            serverName: null,
            status: 'pending',
            result: null,
            error: null,
            isArchive: true,
          });
        }
      }
    },
    removeFile(idx) {
      const item = this.files[idx];
      if (item.previewUrl) URL.revokeObjectURL(item.previewUrl);
      this.files.splice(idx, 1);
    },

    // ===== 批量分析 =====
    async analyzeAll() {
      if (!this.files.length || this.analyzing) return;
      this.analyzing = true;

      try {
        // 第一步：批量上传所有文件（含压缩包），后端解压保存
        const formData = new FormData();
        for (const item of this.files) {
          formData.append('files', item.file, item.originalName);
        }

        const resp = await fetch(`${API_BASE}/upload-batch`, {
          method: 'POST',
          body: formData,
        });
        const batchResult = await resp.json();
        if (!resp.ok) throw new Error(batchResult.detail || '批量上传失败');

        // 第二步：构建图片列表（压缩包解压出的图片 + 原始图片）
        // 先把原始图片和 batch 返回的图片匹配
        const serverImages = batchResult.images; // [{filename, original_name}]
        // 对于非压缩包文件，用 originalName 匹配
        // 对于压缩包，解压后的图片作为新项追加
        const newFiles = [];

        // 先标记原始文件中非压缩包的 serverName
        const archiveNames = new Set();
        for (const item of this.files) {
          if (item.isArchive) {
            archiveNames.add(item.originalName);
          }
        }

        // 非压缩包的原始文件：匹配 server 返回的 filename
        for (const item of this.files) {
          if (item.isArchive) continue;
          const match = serverImages.find(img => img.original_name === item.originalName);
          if (match) {
            item.serverName = match.filename;
            item.status = 'pending';
          }
        }

        // 压缩包解压出的图片：创建新卡片
        for (const img of serverImages) {
          const isFromArchive = archiveNames.has(img.original_name) ||
            !this.files.some(f => f.originalName === img.original_name && !f.isArchive);
          if (isFromArchive && !this.files.some(f => f.serverName === img.filename)) {
            newFiles.push({
              file: null,
              previewUrl: `${API_BASE}/uploads/${img.filename}`,
              originalName: img.original_name,
              serverName: img.filename,
              status: 'pending',
              result: null,
              error: null,
            });
          }
        }

        // 移除压缩包占位卡片
        this.files = this.files.filter(f => !f.isArchive);
        // 追加解压出的新图片
        this.files.push(...newFiles);

        // 第三步：逐个分析
        for (const item of this.files) {
          if (!item.serverName) continue;
          item.status = 'analyzing';
          try {
            const fd = new FormData();
            // 用 server 端文件名构造一个 File-like 请求
            // 但 /upload 接口需要实际文件，所以直接传原始 file
            if (item.file) {
              fd.append('file', item.file, item.originalName);
            } else {
              // 压缩包解压的图片：从服务器获取后重新上传
              const imgResp = await fetch(`${API_BASE}/uploads/${item.serverName}`);
              const blob = await imgResp.blob();
              fd.append('file', blob, item.originalName);
            }

            const analyzeResp = await fetch(`${API_BASE}/upload`, {
              method: 'POST',
              body: fd,
            });
            const analyzeResult = await analyzeResp.json();
            if (!analyzeResp.ok) throw new Error(analyzeResult.detail || '分析失败');

            item.result = analyzeResult.data;
            // data 现在是数组，每个商品添加 elementsText
            item.result.forEach(r => {
              r.elementsText = Array.isArray(r.elements)
                ? r.elements.join('、') : '';
            });
            item.status = 'done';
          } catch (err) {
            item.status = 'error';
            item.error = err.message;
          }
        }

        const doneCount = this.files.filter(f => f.status === 'done').length;
        this.showMessage(`分析完成：${doneCount}/${this.files.length} 成功`, doneCount > 0 ? 'success' : 'error');
      } catch (err) {
        this.showMessage('批量处理失败: ' + err.message, 'error');
      } finally {
        this.analyzing = false;
      }
    },

    // ===== 导出 =====
    async exportExcel() {
      const items = this.files
        .filter(f => f.status === 'done' && f.result)
        .flatMap(f => f.result.map(r => ({
          ...r,
          elements: r.elementsText
            ? r.elementsText.split('、').map(s => s.trim()).filter(Boolean)
            : [],
        })));
      if (!items.length) return;

      try {
        const resp = await fetch(`${API_BASE}/export`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ items }),
        });
        if (!resp.ok) throw new Error('导出失败');
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = '报关数据.xlsx';
        a.click();
        URL.revokeObjectURL(url);
        this.showMessage('Excel已下载', 'success');
      } catch (err) {
        this.showMessage('导出失败: ' + err.message, 'error');
      }
    },

    // ===== 回写知识库 =====
    async submitFeedback() {
      const allGoods = this.files
        .filter(f => f.status === 'done' && f.result)
        .flatMap(f => f.result);
      if (!allGoods.length) return;
      this.submittingFeedback = true;

      try {
        for (const r of allGoods) {
          const elements = r.elementsText
            ? r.elementsText.split('、').map(s => s.trim()).filter(Boolean)
            : [];
          const resp = await fetch(`${API_BASE}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              original_desc: r.original_desc,
              standard_name: r.standard_name,
              hs_code: r.hs_code,
              tariff_rate: r.tariff_rate,
              elements,
              quantity: r.quantity,
              unit: r.unit,
            }),
          });
          if (!resp.ok) throw new Error('提交失败');
        }
        this.showMessage('已回写知识库', 'success');
      } catch (err) {
        this.showMessage('提交失败: ' + err.message, 'error');
      } finally {
        this.submittingFeedback = false;
      }
    },

    // ===== 图片放大 =====
    enlargeImage(url) {
      this.enlargedImage = url;
    },

    // ===== 消息 =====
    showMessage(text, type) {
      this.message = { text, type };
      setTimeout(() => { this.message = { text: '', type: '' }; }, 3000);
    },
  },
}).mount('#app');
