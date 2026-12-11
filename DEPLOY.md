# 发布说明

站点产物在 `docs/`，是纯静态文件，可以直接丢到任意静态服务器或对象存储。

本项目里有两套发布路径：

| 方式 | 用途 | 触发方式 |
| --- | --- | --- |
| GitHub Pages | 先试水，验证收录与排名 | 推送到 `main` 分支，Actions 自动构建部署 |
| rsync 到服务器 | 正式上线 | 后台点"发布"，或手工执行 rsync 命令 |

---

## 一、先在本地跑通

```powershell
# 构建
python src/build.py

# 严格验收（链接、H1、canonical、alt、JSON-LD）
python tools/check_site.py

# 起本地预览（后台）
Start-Process -FilePath 'C:\Program Files\nodejs\node.exe' -ArgumentList 'src/server.js' `
  -WorkingDirectory 'D:/minimax code/xinpu-cn-site/admin' -WindowStyle Hidden
```

预览地址：`http://127.0.0.1:8181/site/`，管理后台：`http://127.0.0.1:8181/admin/`

---

## 二、GitHub Pages（试水）

### 1. 建仓库

在 GitHub 上新建一个仓库，名字建议 `cn.jsxpgz.com`，**不要**勾选 README / .gitignore / License
（本地已经有内容），仓库可以设为 Public（Pages 免费版要求公开）。

### 2. 连远程并推送

```powershell
cd 'D:/minimax code/xinpu-cn-site'
git remote add origin https://github.com/<你的账号>/cn.jsxpgz.com.git
git push -u origin main
```

推送需要凭据。两种方式任选：
- 用 GitHub Desktop / IDE 里的账号登录后推送
- 或配置凭据管理器后用命令行推送

### 3. 打开 Pages

仓库 → Settings → Pages → Source 选 **GitHub Actions**。
第一次推送后 1–3 分钟会出 `https://<账号>.github.io/cn.jsxpgz.com/`。

### 4. 绑定 cn.jsxpgz.com

1. 域名服务商处加一条 **CNAME** 记录：

   | 主机记录 | 记录类型 | 线路 | 记录值 |
   | --- | --- | --- | --- |
   | cn | CNAME | 默认 | `<你的账号>.github.io` |

2. 仓库 Settings → Pages → Custom domain 填 `cn.jsxpgz.com`，保存。
   保存后勾选 "Enforce HTTPS"。
3. `docs/CNAME` 文件里已经写了 `cn.jsxpgz.com`，构建时自动带上。

DNS 生效通常 10 分钟到 24 小时。生效后老站 `www.xpdrying.com` **不做 301**，
两个站并行跑一段时间再决定。

---

## 三、服务器部署（正式）

### 1. 后台配置

编辑 `admin/config.json`：

```json
{
  "publish": {
    "mode": "rsync",
    "remote": "origin",
    "branch": "main",
    "rsyncHost": "你的服务器IP",
    "rsyncUser": "deploy",
    "rsyncPath": "/var/www/cn.jsxpgz.com",
    "rsyncSshPort": 22
  }
}
```

然后在后台点"发布"，会执行 `rsync -az --delete docs/ deploy@服务器:/var/www/cn.jsxpgz.com/`。

### 2. 手工 rsync

```bash
rsync -az --delete --exclude '.git' \
  'D:/minimax code/xinpu-cn-site/docs/' \
  deploy@服务器:/var/www/cn.jsxpgz.com/
```

Windows 上如果没有 rsync，可以用 `scp` 或打包后上传：

```powershell
Compress-Archive -Path 'D:/minimax code/xinpu-cn-site/docs/*' -DestinationPath 'site.zip' -Force
scp site.zip deploy@服务器:/tmp/
```

### 3. Nginx 配置

```nginx
server {
    listen 80;
    server_name cn.jsxpgz.com;
    root /var/www/cn.jsxpgz.com;
    index index.html;

    # 页面是目录结构的 index.html
    location / {
        try_files $uri $uri/ $uri/index.html =404;
    }

    # 资源指纹在文件名里，可以长缓存
    location ~* \.(webp|png|jpg|jpeg|svg|woff2)$ {
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # HTML 每次都取新的
    location ~* \.html$ {
        add_header Cache-Control "no-cache";
    }

    gzip on;
    gzip_types text/css application/javascript text/html application/json image/svg+xml;
    gzip_min_length 1024;

    location = /robots.txt  { add_header Cache-Control "no-cache"; }
    location = /sitemap.xml { add_header Cache-Control "no-cache"; }

    access_log /var/log/nginx/cn.jsxpgz.com.access.log;
    error_log  /var/log/nginx/cn.jsxpgz.com.error.log;
}
```

配好 HTTPS（certbot 或公司现有证书）之后，把 `http` 跳到 `https`：

```nginx
server {
    listen 80;
    server_name cn.jsxpgz.com;
    return 301 https://$host$request_uri;
}
```

---

## 四、发布前检查清单

- [ ] `python src/build.py` 无报错
- [ ] `python tools/check_site.py` 全部通过（含 alt 与图片事实档案的一致性校验）
- [ ] `python tools/check_compliance.py` 无绝对化用语、无医疗功效表述、无站外素材
- [ ] `node tools/interact.js` 交互验证全通过（灯箱不跳外域、移动端抽屉可用）
- [ ] 首页、案例页、产品页各截一张图看过
- [ ] 手机宽度（390px）看过一遍
- [ ] `docs/sitemap.xml` 里的地址是 `https://cn.jsxpgz.com/...`
- [ ] `docs/robots.txt` 里的 Sitemap 指向正确域名
- [ ] 后台能改字、能换图、能构建
- [ ] **ICP 备案**：页脚标注的 `苏ICP备2023017035号-2` 归属主站 `www.jsxpdrying.com`；
      `cn.jsxpgz.com` 备案申请完成后，删掉 `src/content/site.json` 里的
      `contact.icp_note` 中的"备案申请中"字样，并把 `contact.icp` 改成本域名自己的备案号

---

## 五、图片 alt 的维护方式

站点的图片 alt 不写在模板里，唯一来源是 `tools/reference/image-facts.txt`：

- 每条 `U编号 = alt 文本` 是某个独立画面的最终 alt，同一画面在所有页面共用同一句
- 路径对应区把站点引用路径映射到 U 编号
- 画面补充说明区记录核对时的细节，供人工复查

改图或加图时：

1. 用 `python tools/unique_sheet.py` 生成去重看图板（同一原图在多个目录下的副本会合并）
2. 用 `python tools/rest_sheet.py '<目录名>'` 看某个目录里还没被引用的图
3. 看图确认画面内容，在事实档案里补 `U编号 = alt 文本` 与路径对应
4. 跑 `python tools/apply_image_facts.py` 把 alt 写回 `src/content/*.json`
5. 跑 `python tools/check_image_alts.py` 校验一致性（`check_site.py` 会自动带上这项）

**不要凭目录名或设备词想象 alt。** 页面上的每张图都要能说出照片里到底有什么。
